from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from apps.documents.forms import AttachmentForm
from apps.documents.services import attachments_for
from .forms import StockEntryForm, StockOutputForm
from .models import StockEntry, StockOutput, StockLedger
from .services import approve_entry, approve_output

@login_required
@permission_required('manage_stock')
def entry_list(request):
    qs = StockEntry.objects.select_related('product','warehouse','unit','base_unit','employee').all()
    status = request.GET.get('status','')
    if status:
        qs = qs.filter(status=status)
    return render(request, 'stock/entries.html', {'entries': qs[:300], 'status': status})

@login_required
@permission_required('manage_stock')
def entry_create(request):
    form = StockEntryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        entry = form.save()
        if entry.is_high_value:
            messages.warning(request, 'Katta summa: tasdiqlashdan oldin hujjat/rasm/chek/nakladnoy biriktirish majburiy.')
        else:
            messages.success(request, 'Xomashyo kirim tasdiq kutish holatida saqlandi.')
        return redirect('stock_entry_detail', pk=entry.pk)
    return render(request, 'common/form.html', {'form': form, 'title': 'Xomashyo kirim kiritish'})

@login_required
@permission_required('manage_stock')
def entry_detail(request, pk):
    entry = get_object_or_404(StockEntry.objects.select_related('product','warehouse','unit','base_unit','employee','approved_by'), pk=pk)
    attachments = attachments_for('stock_entry', entry.pk)
    return render(request, 'stock/entry_detail.html', {'entry': entry, 'attachments': attachments, 'attachment_form': AttachmentForm(), 'entity_type': 'stock_entry', 'entity_id': entry.pk})

@login_required
@require_POST
@permission_required('approve_operations')
def entry_approve(request, pk):
    entry = get_object_or_404(StockEntry, pk=pk)
    try:
        approve_entry(entry, request.user)
        messages.success(request, 'Kirim tasdiqlandi va ombor ledgeriga yozildi.')
    except Exception as e:
        messages.error(request, str(e))
    return redirect('stock_entry_detail', pk=pk)

@login_required
@require_POST
@permission_required('approve_operations')
def entry_reject(request, pk):
    entry = get_object_or_404(StockEntry, pk=pk)
    if entry.status == 'pending':
        entry.status = 'rejected'; entry.rejected_reason = request.POST.get('reason','')[:1000]; entry.save(update_fields=['status','rejected_reason','updated_at'])
        messages.warning(request, 'Kirim rad etildi.')
    return redirect('stock_entry_detail', pk=pk)

@login_required
@permission_required('manage_stock')
def output_list(request):
    qs = StockOutput.objects.select_related('product','warehouse','unit','base_unit','employee').all()
    status = request.GET.get('status','')
    if status:
        qs = qs.filter(status=status)
    return render(request, 'stock/outputs.html', {'outputs': qs[:300], 'status': status})

@login_required
@permission_required('manage_stock')
def output_create(request):
    form = StockOutputForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        output = form.save()
        messages.success(request, 'Xomashyo chiqim tasdiq kutish holatida saqlandi.')
        return redirect('stock_output_detail', pk=output.pk)
    return render(request, 'common/form.html', {'form': form, 'title': 'Xomashyo chiqim kiritish'})

@login_required
@permission_required('manage_stock')
def output_detail(request, pk):
    output = get_object_or_404(StockOutput.objects.select_related('product','warehouse','unit','base_unit','employee','approved_by'), pk=pk)
    attachments = attachments_for('stock_output', output.pk)
    return render(request, 'stock/output_detail.html', {'output': output, 'attachments': attachments, 'attachment_form': AttachmentForm(), 'entity_type': 'stock_output', 'entity_id': output.pk})

@login_required
@require_POST
@permission_required('approve_operations')
def output_approve(request, pk):
    output = get_object_or_404(StockOutput, pk=pk)
    try:
        approve_output(output, request.user)
        messages.success(request, 'Chiqim tasdiqlandi va ombor ledgeriga yozildi.')
    except Exception as e:
        messages.error(request, str(e))
    return redirect('stock_output_detail', pk=pk)

@login_required
@require_POST
@permission_required('approve_operations')
def output_reject(request, pk):
    output = get_object_or_404(StockOutput, pk=pk)
    if output.status == 'pending':
        output.status = 'rejected'; output.rejected_reason = request.POST.get('reason','')[:1000]; output.save(update_fields=['status','rejected_reason','updated_at'])
        messages.warning(request, 'Chiqim rad etildi.')
    return redirect('stock_output_detail', pk=pk)

@login_required
@permission_required('manage_stock')
def ledger_list(request):
    qs = StockLedger.objects.select_related('product','warehouse','base_unit','unit').all()[:500]
    return render(request, 'stock/ledger.html', {'rows': qs})
