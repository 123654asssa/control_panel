import logging

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)

try:
    from apps.security.forms import LockingAuthenticationForm
    from apps.security.services import (
        record_login_failure,
        record_login_success,
        should_require_2fa,
        generate_otp_for_user,
    )
except Exception:
    # Security module may not be migrated yet — safe fallback.
    LockingAuthenticationForm = None
    record_login_failure = record_login_success = should_require_2fa = generate_otp_for_user = None


class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True
    if LockingAuthenticationForm:
        authentication_form = LockingAuthenticationForm

    def form_valid(self, form):
        user = form.get_user()
        if record_login_success:
            try:
                record_login_success(user, self.request)
            except Exception as exc:
                logger.warning('record_login_success failed: %s', exc)
        if should_require_2fa:
            try:
                if should_require_2fa(user):
                    self.request.session['pre_2fa_user_id'] = user.id
                    if generate_otp_for_user:
                        generate_otp_for_user(user)
                    messages.warning(self.request, "Qo'shimcha tasdiqlash kodi talab qilindi.")
                    return redirect('security_2fa_verify')
            except Exception as exc:
                logger.warning('2FA check failed: %s', exc)
        return super().form_valid(form)

    def form_invalid(self, form):
        username = self.request.POST.get('username', '')
        if record_login_failure:
            try:
                record_login_failure(username, self.request, reason='invalid_credentials_or_locked')
            except Exception as exc:
                logger.warning('record_login_failure failed: %s', exc)
        messages.error(
            self.request,
            "Login yoki parol noto'g'ri. Ko'p muvaffaqiyatsiz urinishdan so'ng login vaqtincha bloklanadi.",
        )
        return super().form_invalid(form)


@login_required
def dashboard(request):
    period_key = request.GET.get('period', 'today')
    start = request.GET.get('start')
    end = request.GET.get('end')
    context = {}
    try:
        from apps.reports.services import (
            get_dashboard_metrics,
            get_employee_responsibility,
            get_pending_approval_rows,
            get_warehouse_balances,
            resolve_period,
        )
        period = resolve_period(period_key, start, end)
        context.update({
            'period': period,
            'metrics': get_dashboard_metrics(period),
            'employee_rows': get_employee_responsibility(period, limit=8),
            'warehouse_rows': get_warehouse_balances(limit=8),
            'approval_rows': get_pending_approval_rows(limit=8),
        })
    except Exception as exc:
        logger.error('Dashboard metrics error: %s', exc, exc_info=True)
        context['dashboard_error'] = str(exc)
        # Minimal fallback counts so the page never crashes.
        try:
            from apps.approvals.models import Approval
            context.update({
                'pending_approvals': Approval.objects.filter(status='pending').count(),
                'high_value_approvals': Approval.objects.filter(status='pending', is_high_value=True).count(),
            })
        except Exception:
            context.setdefault('pending_approvals', 0)
            context.setdefault('high_value_approvals', 0)
        try:
            from apps.corrections.models import CorrectionRequest
            context['pending_corrections'] = CorrectionRequest.objects.filter(status='pending').count()
        except Exception:
            context.setdefault('pending_corrections', 0)

    try:
        from apps.security.services import get_security_overview
        context['security_overview'] = get_security_overview()
    except Exception:
        pass

    return render(request, 'dashboard.html', context)


@require_POST
def logout_view(request):
    """Logout must be POST-only to prevent CSRF-based forced logout attacks."""
    logout(request)
    messages.info(request, 'Tizimdan chiqdingiz.')
    return redirect('login')
