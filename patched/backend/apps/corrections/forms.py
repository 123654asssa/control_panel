import json
from django import forms
from .models import CorrectionRequest, TARGET_ENTITY_CHOICES

HELP_TEXT = '''
Hisobga ta’sir qiladigan maydonlar Phase 8 domain correction ledger orqali yuradi.
Misollar:
Xomashyo kirim: {"quantity":"12000", "price_per_unit":"3800", "paid_amount":"10000000"}
Xomashyo chiqim: {"quantity":"7500"}
Savdo/nasiya: {"quantity":"5000", "price_per_unit":"3900", "paid_amount":"5000000"}
Pul operatsiyasi: {"amount":"15000000"}
Qarz: {"total_amount":"50000000", "due_date":"2026-06-01"}
'''

class CorrectionRequestForm(forms.Form):
    target_entity_type = forms.ChoiceField(label='Qaysi bo‘lim?', choices=TARGET_ENTITY_CHOICES)
    target_entity_id = forms.IntegerField(label='Yozuv ID raqami')
    reason = forms.CharField(label='Nima uchun tuzatish kerak?', widget=forms.Textarea(attrs={'rows':3}))
    new_data_text = forms.CharField(
        label='Yangi qiymatlar JSON ko‘rinishda',
        help_text=HELP_TEXT,
        widget=forms.Textarea(attrs={'rows':8, 'placeholder':'{"quantity":"12000", "paid_amount":"10000000"}'}),
    )

    def clean_new_data_text(self):
        value = self.cleaned_data['new_data_text']
        try:
            data = json.loads(value)
        except Exception as exc:
            raise forms.ValidationError(f'JSON noto‘g‘ri: {exc}')
        if not isinstance(data, dict):
            raise forms.ValidationError('Yangi qiymatlar JSON object bo‘lishi kerak.')
        if not data:
            raise forms.ValidationError('Kamida bitta maydon kiriting.')
        blocked = {'status','approved_by','approved_at','id','pk','created_at','updated_at'}
        bad = sorted(set(data) & blocked)
        if bad:
            raise forms.ValidationError(f'Bu maydonlarni correction orqali kiritish mumkin emas: {", ".join(bad)}')
        return data

class CorrectionDecisionForm(forms.Form):
    comment = forms.CharField(label='Izoh / sabab', required=False, widget=forms.Textarea(attrs={'rows':3}))
