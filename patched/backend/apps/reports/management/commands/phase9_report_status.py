from django.core.management.base import BaseCommand
from apps.reports.services import get_dashboard_metrics, resolve_period

class Command(BaseCommand):
    help = 'Phase 9 dashboard/report yadrosi holatini tekshiradi.'

    def handle(self, *args, **options):
        period = resolve_period('today')
        metrics = get_dashboard_metrics(period)
        self.stdout.write(self.style.SUCCESS('Phase 9 report status OK'))
        self.stdout.write(f"Period: {period.label} ({period.start_date} - {period.end_date})")
        self.stdout.write(f"Pul kirim: {metrics.get('money_in')} | Pul chiqim: {metrics.get('money_out')}")
        self.stdout.write(f"Tasdiq kutilmoqda: {metrics.get('pending_approvals')}")
