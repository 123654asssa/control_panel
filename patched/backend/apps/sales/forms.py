from django import forms
from .models import Sale
from .services import prepare_sale

class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ['customer','sale_type','source_warehouse','product','quantity','unit','price_per_unit','currency','payment_type','payment_method','paid_amount','due_date','employee','comment']

    def save(self, commit=True):
        obj = super().save(commit=False)
        prepare_sale(obj)
        if commit:
            obj.save()
        return obj
