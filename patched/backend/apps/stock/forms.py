from django import forms
from .models import StockEntry, StockOutput
from .services import prepare_entry, prepare_output

class StockEntryForm(forms.ModelForm):
    class Meta:
        model = StockEntry
        fields = ['supplier_name','warehouse','product','quantity','unit','price_per_unit','currency','payment_type','paid_amount','vehicle_number','driver_name','document_number','humidity_percent','employee','comment']

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj = prepare_entry(obj)
        obj.status = 'pending'
        if commit:
            obj.save()
        return obj

class StockOutputForm(forms.ModelForm):
    class Meta:
        model = StockOutput
        fields = ['warehouse','product','quantity','unit','output_type','receiver_name','purpose','employee','comment']

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj = prepare_output(obj)
        obj.status = 'pending'
        if commit:
            obj.save()
        return obj
