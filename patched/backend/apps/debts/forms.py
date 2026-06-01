from django import forms
from .models import DebtPayment
from .services import prepare_debt_payment

class DebtPaymentForm(forms.ModelForm):
    class Meta:
        model = DebtPayment
        fields = ['amount','currency','payment_method','employee','comment']

    def __init__(self, *args, **kwargs):
        self.debt = kwargs.pop('debt', None)
        super().__init__(*args, **kwargs)
        if self.debt:
            self.fields['currency'].initial = self.debt.currency

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.debt:
            obj.debt = self.debt
            obj.currency = self.debt.currency
        prepare_debt_payment(obj)
        if commit:
            obj.save()
        return obj
