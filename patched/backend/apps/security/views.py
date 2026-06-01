from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.conf import settings
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import TwoFactorCodeForm
from .models import LoginAttempt, SecurityEvent, UserTwoFactor
from .services import create_security_event, generate_otp_for_user, get_security_overview

User = get_user_model()


@login_required
@permission_required('manage_security')
def security_home(request):
    overview = get_security_overview()
    events = SecurityEvent.objects.all()[:100]
    attempts = LoginAttempt.objects.all()[:40]
    two_factors = UserTwoFactor.objects.select_related('user').all()[:50]
    return render(request, 'security/home.html', {
        'overview': overview,
        'events': events,
        'attempts': attempts,
        'two_factors': two_factors,
    })


@login_required
@require_POST
@permission_required('manage_security')
def resolve_event(request, pk):
    event = get_object_or_404(SecurityEvent, pk=pk)
    if request.method == 'POST':
        event.resolve(request.user)
        create_security_event(
            event_type='security_event_resolved',
            title=f'Security event yopildi: #{event.id}',
            severity='info',
            source='web',
            request=request,
            user=request.user,
            metadata={'resolved_event_id': event.id},
        )
        messages.success(request, 'Security hodisa yopildi.')
    return redirect('security_home')


def two_factor_verify(request):
    user_id = request.session.get('pre_2fa_user_id')
    if not user_id:
        return redirect('login')
    user = get_object_or_404(User, pk=user_id, is_active=True)
    obj, _ = UserTwoFactor.objects.get_or_create(user=user)
    form = TwoFactorCodeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if obj.verify_code(form.cleaned_data['code']):
            login(request, user)
            request.session.pop('pre_2fa_user_id', None)
            create_security_event(
                event_type='two_factor_success',
                title=f'2FA muvaffaqiyatli: {user.username}',
                severity='info',
                source='web',
                request=request,
                user=user,
            )
            return redirect('dashboard')
        create_security_event(
            event_type='two_factor_failed',
            title=f'2FA noto‘g‘ri kod: {user.username}',
            severity='critical',
            source='web',
            request=request,
            user=user,
        )
        messages.error(request, 'Kod noto‘g‘ri yoki muddati tugagan.')
    return render(request, 'security/login_otp.html', {'form': form, 'user_obj': user})


@login_required
@require_POST
@permission_required('manage_security')
def generate_my_2fa_code(request):
    """Boshlang‘ich 2FA test: real Telegram yuborish keyingi phase’da ulanadi.

    Hozircha kod yaratish auditga yoziladi; production’da faqat Telegram yuborish yoqilgandan keyin ishlatiladi.
    """
    if request.method == 'POST':
        raw = generate_otp_for_user(request.user)
        if settings.DEBUG:
            messages.warning(request, f'Test 2FA kodi yaratildi: {raw}. Production’da bu kod Telegram orqali yuboriladi.')
        else:
            messages.success(request, '2FA kod yaratildi. Production rejimida kod sahifada ko‘rsatilmaydi.')
    return redirect('security_home')
