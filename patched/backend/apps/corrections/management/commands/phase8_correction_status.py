from django.core.management.base import BaseCommand
from apps.corrections.models import CorrectionLedger, CorrectionRequest

class Command(BaseCommand):
    help = 'Phase 8 correction ledger statusini ko‘rsatadi.'

    def handle(self, *args, **options):
        pending = CorrectionRequest.objects.filter(status='pending').count()
        waiting = CorrectionRequest.objects.filter(status='approved', requires_domain_adjustment=True).count()
        applied = CorrectionRequest.objects.filter(status='applied').count()
        ledgers = CorrectionLedger.objects.count()
        self.stdout.write(self.style.SUCCESS(
            f'Corrections: pending={pending}, domain_waiting={waiting}, applied={applied}, ledgers={ledgers}'
        ))
