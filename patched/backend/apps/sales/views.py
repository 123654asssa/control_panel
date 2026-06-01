from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from apps.documents.forms import AttachmentForm
from apps.documents.models import Attachment
from django.db.models import Sum
from .forms import SaleForm
from .models import Sale
from .services import approve_sale, reject_sale

@login_required
@permission_required('manage_sales')
def sale_list(request):
    qs = Sale.objects.select_related('customer','product','source_warehouse','employee').all()
    stype = request.GET.get('type','').strip()
    status = request.GET.get('status','').strip()
    if stype:
        qs = qs.filter(sale_type=stype)
    if status:
        qs = qs.filter(status=status)
    total = qs.filter(status='approved').aggregate(s=Sum('total_amount'))['s'] or 0
    debt_total = qs.filter(status='approved').aggregate(s=Sum('debt_amount'))['s'] or 0
    return render(request, 'sales/list.html', {'sales': qs[:300], 'stype': stype, 'status': status, 'total': total, 'debt_total': debt_total})

@login_required
@permission_required('manage_sales')
def sale_create(request):
    form = SaleForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Savdo pending holatda saqlandi.')
        return redirect('sale_detail', pk=obj.pk)
    return render(request, 'sales/form.html', {'form': form})

@login_required
@permission_required('manage_sales')
def sale_detail(request, pk):
    sale = get_object_or_404(Sale.objects.select_related('customer','product','source_warehouse','employee','approved_by'), pk=pk)
    attachments = Attachment.objects.filter(entity_type='sale', entity_id=sale.id, is_deleted=False)
    return render(request, 'sales/detail.html', {'sale': sale, 'attachments': attachments, 'attachment_form': AttachmentForm()})

@login_required
@require_POST
@permission_required('approve_operations')
def sale_approve(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if request.method == 'POST':
        try:
            approve_sale(sale, request.user)
            messages.success(request, 'Savdo tasdiqlandi.')
        except Exception as exc:
            messages.error(request, str(exc))
    return redirect('sale_detail', pk=pk)

@login_required
@require_POST
@permission_required('approve_operations')
def sale_reject(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if request.method == 'POST':
        try:
            reject_sale(sale, request.user, request.POST.get('reason',''))
            messages.success(request, 'Savdo rad etildi.')
        except Exception as exc:
            messages.error(request, str(exc))
    return redirect('sale_detail', pk=pk)
