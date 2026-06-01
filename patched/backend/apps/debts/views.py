from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.views.decorators.http import require_POST
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from apps.documents.forms import AttachmentForm
from apps.documents.models import Attachment
from django.utils import timezone
from .forms import DebtPaymentForm
from .models import Debt, DebtPayment
from .services import approve_debt_payment

@login_required
@permission_required('manage_debts')
def debt_list(request):
    qs = Debt.objects.select_related('partner').all()
    dtype = request.GET.get('type','').strip()
    status = request.GET.get('status','').strip()
    if dtype:
        qs = qs.filter(debt_type=dtype)
    if status:
        qs = qs.filter(status=status)
    total_remaining = qs.exclude(status='cancelled').aggregate(s=Sum('remaining_amount'))['s'] or 0
    return render(request, 'debts/list.html', {'debts': qs[:300], 'dtype': dtype, 'status': status, 'total_remaining': total_remaining})

@login_required
@permission_required('manage_debts')
def overdue_debts(request):
    today = timezone.localdate()
    qs = Debt.objects.select_related('partner').filter(status__in=['open','partial','overdue'], due_date__lt=today).exclude(remaining_amount=0)
    return render(request, 'debts/list.html', {'debts': qs[:300], 'dtype': '', 'status': 'overdue', 'total_remaining': qs.aggregate(s=Sum('remaining_amount'))['s'] or 0})

@login_required
@permission_required('manage_debts')
def debt_detail(request, pk):
    debt = get_object_or_404(Debt.objects.select_related('partner'), pk=pk)
    form = DebtPaymentForm(request.POST or None, debt=debt)
    if request.method == 'POST' and form.is_valid():
        payment = form.save()
        messages.success(request, 'Qarz to‘lovi pending holatda saqlandi.')
        return redirect('debt_detail', pk=debt.pk)
    attachments = Attachment.objects.filter(entity_type='debt', entity_id=debt.id, is_deleted=False)
    return render(request, 'debts/detail.html', {'debt': debt, 'form': form, 'payments': debt.payments.select_related('employee','approved_by')[:100], 'attachments': attachments, 'attachment_form': AttachmentForm()})

@login_required
@require_POST
@permission_required('approve_operations')
def debt_payment_approve(request, pk):
    payment = get_object_or_404(DebtPayment, pk=pk)
    debt_id = payment.debt_id
    if request.method == 'POST':
        try:
            approve_debt_payment(payment, request.user)
            messages.success(request, 'Qarz to‘lovi tasdiqlandi.')
        except Exception as exc:
            messages.error(request, str(exc))
    return redirect('debt_detail', pk=debt_id)
