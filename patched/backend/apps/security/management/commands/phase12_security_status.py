from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.security.models import LoginAttempt, SecurityEvent, UserTwoFactor
from apps.security.services import get_security_overview


class Command(BaseCommand):
    help = 'Control Panel Phase 12 security status'

    def handle(self, *args, **options):
        overview = get_security_overview()
        self.stdout.write(self.style.SUCCESS('Control Panel Phase 12 security status'))
        for key, value in overview.items():
            self.stdout.write(f'- {key}: {value}')
        self.stdout.write(f'- total_security_events: {SecurityEvent.objects.count()}')
        self.stdout.write(f'- total_login_attempts: {LoginAttempt.objects.count()}')
        self.stdout.write(f'- two_factor_records: {UserTwoFactor.objects.count()}')
        self.stdout.write(f'- checked_at: {timezone.now().isoformat()}')
