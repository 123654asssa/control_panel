from django import forms

class ApprovalDecisionForm(forms.Form):
    comment = forms.CharField(label='Izoh / sabab', required=False, widget=forms.Textarea(attrs={'rows':3}))
