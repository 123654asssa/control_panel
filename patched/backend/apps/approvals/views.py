from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ApprovalDecisionForm
from .models import Approval
from .services import approve_approval, reject_approval, get_target, snapshot

@login_required
@permission_required('approve_operations')
def approval_list(request):
    status = request.GET.get('status','pending')
    entity_type = request.GET.get('entity_type','')
    qs = Approval.objects.select_related('requested_by_employee','approved_by').order_by('-created_at')
    if status:
        qs = qs.filter(status=status)
    if entity_type:
        qs = qs.filter(entity_type=entity_type)
    context = {
        'approvals': qs[:300],
        'status': status,
        'entity_type': entity_type,
        'pending_count': Approval.objects.filter(status='pending').count(),
        'high_value_count': Approval.objects.filter(status='pending', is_high_value=True).count(),
    }
    return render(request, 'approvals/list.html', context)

@login_required
@permission_required('approve_operations')
def approval_detail(request, pk):
    approval = get_object_or_404(Approval, pk=pk)
    target = None
    target_snapshot = {}
    try:
        target = get_target(approval.entity_type, approval.entity_id)
        target_snapshot = snapshot(target)
    except Exception as exc:
        messages.error(request, f'Target topilmadi yoki o‘qilmadi: {exc}')
    form = ApprovalDecisionForm()
    return render(request, 'approvals/detail.html', {'approval': approval, 'target': target, 'target_snapshot': target_snapshot, 'form': form})

@login_required
@require_POST
@permission_required('approve_operations')
def approval_approve(request, pk):
    approval = get_object_or_404(Approval, pk=pk)
    form = ApprovalDecisionForm(request.POST)
    if form.is_valid():
        try:
            approve_approval(approval, request.user, form.cleaned_data.get('comment',''))
            messages.success(request, 'Tasdiqlandi. Hisob-kitoblar domain service orqali yangilandi.')
        except Exception as exc:
            messages.error(request, f'Tasdiqlashda xatolik: {exc}')
    return redirect('approvals:detail', pk=pk)

@login_required
@require_POST
@permission_required('approve_operations')
def approval_reject(request, pk):
    approval = get_object_or_404(Approval, pk=pk)
    form = ApprovalDecisionForm(request.POST)
    if form.is_valid():
        try:
            reject_approval(approval, request.user, form.cleaned_data.get('comment',''))
            messages.success(request, 'Rad etildi va audit logga yozildi.')
        except Exception as exc:
            messages.error(request, f'Rad etishda xatolik: {exc}')
    return redirect('approvals:detail', pk=pk)
