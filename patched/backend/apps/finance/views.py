from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from apps.documents.forms import AttachmentForm
from apps.documents.models import Attachment
from django.db.models import Sum
from .forms import MoneyTransactionForm
from .models import MoneyTransaction
from .services import approve_money_transaction, reject_money_transaction

@login_required
@permission_required('manage_finance')
def money_list(request):
    qs = MoneyTransaction.objects.select_related('partner','employee').all()
    mtype = request.GET.get('type','').strip()
    status = request.GET.get('status','').strip()
    if mtype:
        qs = qs.filter(type=mtype)
    if status:
        qs = qs.filter(status=status)
    total_in = qs.filter(type__in=['money_in','debt_payment_received','sale_payment','refund'], status='approved').aggregate(s=Sum('amount'))['s'] or 0
    total_out = qs.filter(type__in=['money_out','debt_payment_paid','purchase_payment','expense'], status='approved').aggregate(s=Sum('amount'))['s'] or 0
    return render(request, 'finance/list.html', {'items': qs[:300], 'mtype': mtype, 'status': status, 'total_in': total_in, 'total_out': total_out})

@login_required
@permission_required('manage_finance')
def money_create(request):
    form = MoneyTransactionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Pul operatsiyasi pending holatda saqlandi.')
        return redirect('money_detail', pk=obj.pk)
    return render(request, 'finance/form.html', {'form': form})

@login_required
@permission_required('manage_finance')
def money_detail(request, pk):
    obj = get_object_or_404(MoneyTransaction.objects.select_related('partner','employee','approved_by'), pk=pk)
    attachments = Attachment.objects.filter(entity_type='money_transaction', entity_id=obj.id, is_deleted=False)
    return render(request, 'finance/detail.html', {'obj': obj, 'attachments': attachments, 'attachment_form': AttachmentForm()})

@login_required
@require_POST
@permission_required('approve_operations')
def money_approve(request, pk):
    obj = get_object_or_404(MoneyTransaction, pk=pk)
    if request.method == 'POST':
        try:
            approve_money_transaction(obj, request.user)
            messages.success(request, 'Pul operatsiyasi tasdiqlandi.')
        except Exception as exc:
            messages.error(request, str(exc))
    return redirect('money_detail', pk=pk)

@login_required
@require_POST
@permission_required('approve_operations')
def money_reject(request, pk):
    obj = get_object_or_404(MoneyTransaction, pk=pk)
    if request.method == 'POST':
        try:
            reject_money_transaction(obj, request.user, request.POST.get('reason',''))
            messages.success(request, 'Pul operatsiyasi rad etildi.')
        except Exception as exc:
            messages.error(request, str(exc))
    return redirect('money_detail', pk=pk)
