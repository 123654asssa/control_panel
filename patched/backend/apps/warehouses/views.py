from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.contrib import messages
from django.shortcuts import redirect, render
from apps.catalog.models import Product
from .forms import WarehouseForm
from .models import Warehouse
from .services import get_balance

@login_required
@permission_required('manage_warehouses')
def warehouse_list(request):
    return render(request, 'warehouses/list.html', {'warehouses': Warehouse.objects.select_related('responsible_employee').all()})

@login_required
@permission_required('manage_warehouses')
def warehouse_create(request):
    form = WarehouseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save(); messages.success(request, 'Ombor qo‘shildi')
        return redirect('warehouse_list')
    return render(request, 'common/form.html', {'form': form, 'title': 'Ombor qo‘shish'})

@login_required
@permission_required('view_warehouse_balances')
def warehouse_balances(request):
    rows = []
    warehouses = Warehouse.objects.filter(status='active')
    products = Product.objects.filter(status='active').select_related('default_unit')
    for w in warehouses:
        for p in products:
            qty = get_balance(w, p)
            if qty != 0:
                rows.append({'warehouse': w, 'product': p, 'quantity': qty, 'unit': p.default_unit})
    return render(request, 'warehouses/balances.html', {'rows': rows})
