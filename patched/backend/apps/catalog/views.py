from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect, render
from .forms import ProductForm, UnitForm, ProductAliasForm, UnitConversionForm
from .models import Product, Unit, UnitConversion

@login_required
@permission_required('manage_catalog')
def product_list(request):
    q = request.GET.get('q','').strip()
    products = Product.objects.select_related('default_unit').all()
    if q:
        products = products.filter(Q(name_uz__icontains=q) | Q(name_ru__icontains=q) | Q(aliases__alias__icontains=q)).distinct()
    return render(request, 'catalog/products.html', {'products': products[:300], 'q': q})

@login_required
@permission_required('manage_catalog')
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        product = form.save()
        messages.success(request, f'Mahsulot qo‘shildi: {product.name_uz}')
        return redirect('catalog_products')
    return render(request, 'common/form.html', {'form': form, 'title': 'Mahsulot qo‘shish'})

@login_required
@permission_required('manage_catalog')
def unit_list(request):
    return render(request, 'catalog/units.html', {'units': Unit.objects.all(), 'conversions': UnitConversion.objects.select_related('from_unit','to_unit').all()})

@login_required
@permission_required('manage_catalog')
def unit_create(request):
    form = UnitForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save(); messages.success(request, 'Birlik qo‘shildi')
        return redirect('catalog_units')
    return render(request, 'common/form.html', {'form': form, 'title': 'Birlik qo‘shish'})

@login_required
@permission_required('manage_catalog')
def alias_create(request):
    form = ProductAliasForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save(); messages.success(request, 'Alias bog‘landi')
        return redirect('catalog_products')
    return render(request, 'common/form.html', {'form': form, 'title': 'Mahsulot aliasi qo‘shish'})

@login_required
@permission_required('manage_catalog')
def conversion_create(request):
    form = UnitConversionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save(); messages.success(request, 'Konvertatsiya qo‘shildi')
        return redirect('catalog_units')
    return render(request, 'common/form.html', {'form': form, 'title': 'Birlik konvertatsiyasi qo‘shish'})
