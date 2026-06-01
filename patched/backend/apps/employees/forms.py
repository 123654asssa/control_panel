from django import forms
from .models import Employee, TelegramAccount

class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = [
            'full_name', 'phone', 'position', 'role', 'language',
            'status', 'can_use_bot', 'can_use_web', 'note',
        ]
        widgets = {
            'note': forms.Textarea(attrs={'rows': 3}),
        }

class TelegramAccountForm(forms.ModelForm):
    class Meta:
        model = TelegramAccount
        fields = ['telegram_id', 'username', 'first_name', 'last_name', 'is_allowed']
        help_texts = {
            'telegram_id': 'Xodimning Telegram user ID raqami. Faqat shu ID botdan foydalana oladi.',
        }
