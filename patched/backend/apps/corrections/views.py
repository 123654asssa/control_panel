from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CorrectionDecisionForm, CorrectionRequestForm
from .models import CorrectionLedger, CorrectionRequest
from .services import apply_domain_correction, approve_correction, create_correction_request, reject_correction
from apps.approvals.services import get_target, snapshot

@login_required
@permission_required('manage_corrections')
def correction_list(request):
    status = request.GET.get('status','pending')
    qs = CorrectionRequest.objects.select_related('requested_by_employee','approved_by').order_by('-created_at')
    if status:
        qs = qs.filter(status=status)
    return render(request, 'corrections/list.html', {
        'corrections': qs[:300], 'status': status,
        'pending_count': CorrectionRequest.objects.filter(status='pending').count(),
        'domain_count': CorrectionRequest.objects.filter(status='approved', requires_domain_adjustment=True).count(),
        'applied_count': CorrectionRequest.objects.filter(status='applied').count(),
        'ledger_count': CorrectionLedger.objects.count(),
    })

@login_required
@permission_required('manage_corrections')
def correction_create(request):
    if request.method == 'POST':
        form = CorrectionRequestForm(request.POST)
        if form.is_valid():
            try:
                req = create_correction_request(
                    entity_type=form.cleaned_data['target_entity_type'],
                    entity_id=form.cleaned_data['target_entity_id'],
                    reason=form.cleaned_data['reason'],
                    new_data=form.cleaned_data['new_data_text'],
                    requested_by_user=request.user,
                )
                messages.success(request, f'Tuzatish so‘rovi yaratildi: {req.request_number}')
                return redirect('corrections:detail', pk=req.pk)
            except Exception as exc:
                messages.error(request, f'So‘rov yaratishda xatolik: {exc}')
    else:
        form = CorrectionRequestForm(initial={
            'target_entity_type': request.GET.get('entity_type',''),
            'target_entity_id': request.GET.get('entity_id',''),
        })
    return render(request, 'corrections/form.html', {'form': form})

@login_required
@permission_required('manage_corrections')
def correction_detail(request, pk):
    req = get_object_or_404(CorrectionRequest.objects.prefetch_related('ledgers'), pk=pk)
    target = None
    current_snapshot = {}
    try:
        target = get_target(req.target_entity_type, req.target_entity_id)
        current_snapshot = snapshot(target)
    except Exception as exc:
        messages.error(request, f'Target o‘qilmadi: {exc}')
    return render(request, 'corrections/detail.html', {
        'correction': req,
        'target': target,
        'current_snapshot': current_snapshot,
        'form': CorrectionDecisionForm(),
        'ledgers': req.ledgers.select_related('stock_ledger','money_transaction','debt').all(),
    })

@login_required
@require_POST
@permission_required('approve_operations')
def correction_approve(request, pk):
    req = get_object_or_404(CorrectionRequest, pk=pk)
    form = CorrectionDecisionForm(request.POST)
    if form.is_valid():
        try:
            approve_correction(req, request.user, form.cleaned_data.get('comment',''))
            messages.success(request, 'Tuzatish so‘rovi tasdiqlandi.')
        except Exception as exc:
            messages.error(request, f'Tasdiqlashda xatolik: {exc}')
    return redirect('corrections:detail', pk=pk)

@login_required
@require_POST
@permission_required('approve_operations')
def correction_apply_domain(request, pk):
    req = get_object_or_404(CorrectionRequest, pk=pk)
    form = CorrectionDecisionForm(request.POST)
    if form.is_valid():
        try:
            apply_domain_correction(req, request.user, form.cleaned_data.get('comment',''))
            messages.success(request, 'Domain correction ledger qo‘llandi. Eski approved yozuv buzilmadi, farq alohida ledgerga tushdi.')
        except Exception as exc:
            messages.error(request, f'Domain correction qo‘llashda xatolik: {exc}')
    return redirect('corrections:detail', pk=pk)

@login_required
@require_POST
@permission_required('approve_operations')
def correction_reject(request, pk):
    req = get_object_or_404(CorrectionRequest, pk=pk)
    form = CorrectionDecisionForm(request.POST)
    if form.is_valid():
        try:
            reject_correction(req, request.user, form.cleaned_data.get('comment',''))
            messages.success(request, 'Tuzatish so‘rovi rad etildi.')
        except Exception as exc:
            messages.error(request, f'Rad etishda xatolik: {exc}')
    return redirect('corrections:detail', pk=pk)
