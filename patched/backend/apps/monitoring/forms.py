from django import forms

from .models import ErrorEvent


class ResolveErrorForm(forms.Form):
    action = forms.ChoiceField(choices=[('resolved', 'Resolved'), ('ignored', 'Ignored')])
    note = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Izoh'}))


class ErrorFilterForm(forms.Form):
    status = forms.ChoiceField(required=False, choices=[('', 'Barchasi')] + ErrorEvent.STATUS_CHOICES)
    severity = forms.ChoiceField(required=False, choices=[('', 'Barchasi')] + ErrorEvent.SEVERITY_CHOICES)
    source = forms.ChoiceField(required=False, choices=[('', 'Barchasi')] + ErrorEvent.SOURCE_CHOICES)
    q = forms.CharField(required=False, label='Qidirish')
