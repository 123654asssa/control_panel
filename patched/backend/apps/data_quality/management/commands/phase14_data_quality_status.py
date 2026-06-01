from django.core.management.base import BaseCommand
from apps.data_quality.models import DataQualityRule, DuplicateCandidate, ValidationWarning


class Command(BaseCommand):
    help = 'Phase 14 Data Quality holatini chiqaradi.'

    def handle(self, *args, **options):
        self.stdout.write('Control Panel Phase 14 — Data Quality Smart Core')
        self.stdout.write(f'Active rules: {DataQualityRule.objects.filter(is_active=True).count()}')
        self.stdout.write(f'Pending duplicates: {DuplicateCandidate.objects.filter(status="pending").count()}')
        self.stdout.write(f'Open warnings: {ValidationWarning.objects.filter(status="open").count()}')
        self.stdout.write(f'Critical warnings: {ValidationWarning.objects.filter(status="open", severity="critical").count()}')
