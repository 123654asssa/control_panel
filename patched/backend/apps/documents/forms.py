from django import forms

from .models import Attachment, validate_upload_file

class AttachmentForm(forms.ModelForm):
    class Meta:
        model = Attachment
        fields = ['document_type', 'file', 'note']
        widgets = {
            'note': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Izoh: hujjat raqami, chek, sabab...'}),
        }

    def clean_file(self):
        f = self.cleaned_data.get('file')
        if f:
            validate_upload_file(f)
        return f
