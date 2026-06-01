from django import forms
from .models import Product, ProductAlias, Unit, UnitConversion

class UnitForm(forms.ModelForm):
    class Meta:
        model = Unit
        fields = ['code','name_uz','name_ru','symbol','is_base','status']

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name_uz','name_ru','type','default_unit','min_stock_quantity','min_reasonable_price','max_reasonable_price','status','note']

class ProductAliasForm(forms.ModelForm):
    class Meta:
        model = ProductAlias
        fields = ['product','alias','language','note']

class UnitConversionForm(forms.ModelForm):
    class Meta:
        model = UnitConversion
        fields = ['from_unit','to_unit','multiplier','note']
