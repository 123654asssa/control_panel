from django.core.management.base import BaseCommand
from apps.security.models import SecuritySetting


DEFAULTS = {
    'login_max_failed_attempts': ('5', 'Noto‘g‘ri parol urinishlari limiti'),
    'login_lock_minutes': ('15', 'Login blok muddati, daqiqa'),
    'idle_timeout_minutes': ('120', 'Faol bo‘lmagan web sessiya muddati'),
    'superadmin_2fa_required': ('false', 'Super Admin uchun 2FA majburiy qilish'),
    'unknown_telegram_alert': ('true', 'Noma’lum Telegram ID bo‘yicha alert yaratish'),
}


class Command(BaseCommand):
    help = 'Seed Phase 12 security settings'

    def handle(self, *args, **options):
        created = 0
        for key, (value, description) in DEFAULTS.items():
            _, was_created = SecuritySetting.objects.get_or_create(
                key=key,
                defaults={'value': value, 'description': description},
            )
            created += int(was_created)
        self.stdout.write(self.style.SUCCESS(f'Phase 12 security settings ready. Created: {created}'))
