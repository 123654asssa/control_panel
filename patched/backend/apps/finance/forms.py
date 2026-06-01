from django import forms
from .models import MoneyTransaction
from .services import prepare_money_transaction

class MoneyTransactionForm(forms.ModelForm):
    class Meta:
        model = MoneyTransaction
        fields = ['type','amount','currency','payment_method','partner','employee','description','comment']

    def save(self, commit=True):
        obj = super().save(commit=False)
        prepare_money_transaction(obj)
        if commit:
            obj.save()
        return obj
