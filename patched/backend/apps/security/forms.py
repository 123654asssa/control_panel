from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils import timezone

from .services import user_lock_status


class LockingAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        locked, remaining = user_lock_status(user)
        if locked:
            minutes = max(1, remaining // 60) if remaining else 1
            raise ValidationError(
                f'Bu foydalanuvchi vaqtincha bloklangan. Taxminan {minutes} daqiqadan keyin urinib ko‘ring.',
                code='locked',
            )
        return super().confirm_login_allowed(user)


class TwoFactorCodeForm(forms.Form):
    code = forms.CharField(label='Tasdiqlash kodi', max_length=8, min_length=4)

    def clean_code(self):
        return ''.join(ch for ch in self.cleaned_data['code'] if ch.isdigit())
