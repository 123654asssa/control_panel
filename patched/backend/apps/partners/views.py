from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import PartnerForm
from .models import Partner

@login_required
@permission_required('manage_partners')
def partner_list(request):
    qs = Partner.objects.all()
    q = request.GET.get('q','').strip()
    ptype = request.GET.get('type','').strip()
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(phone__icontains=q) | qs.filter(inn__icontains=q)
    if ptype:
        qs = qs.filter(type=ptype)
    return render(request, 'partners/list.html', {'partners': qs[:300], 'q': q, 'ptype': ptype})

@login_required
@permission_required('manage_partners')
def partner_create(request):
    form = PartnerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Hamkor saqlandi.')
        return redirect('partner_detail', pk=obj.pk)
    return render(request, 'partners/form.html', {'form': form})

@login_required
@permission_required('manage_partners')
def partner_detail(request, pk):
    partner = get_object_or_404(Partner, pk=pk)
    return render(request, 'partners/detail.html', {'partner': partner})
