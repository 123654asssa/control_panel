from django import forms
from .models import DataQualityRule, DuplicateCandidate, ValidationWarning


class SmartCheckForm(forms.Form):
    entity_type = forms.ChoiceField(choices=[('product', 'Mahsulot'), ('partner', 'Hamkor')])
    name = forms.CharField(max_length=220, label='Nom')
    phone = forms.CharField(max_length=40, required=False, label='Telefon')
    inn = forms.CharField(max_length=32, required=False, label='INN/STIR')


class RuleForm(forms.ModelForm):
    class Meta:
        model = DataQualityRule
        fields = ['name', 'rule_type', 'is_active', 'severity', 'min_value', 'max_value', 'threshold', 'message_uz', 'message_ru']


class DuplicateResolveForm(forms.ModelForm):
    class Meta:
        model = DuplicateCandidate
        fields = ['status', 'resolution_note']


class WarningResolveForm(forms.ModelForm):
    class Meta:
        model = ValidationWarning
        fields = ['status', 'resolution_note']
