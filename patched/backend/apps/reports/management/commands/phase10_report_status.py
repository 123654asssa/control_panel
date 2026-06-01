from django.core.management.base import BaseCommand
from apps.reports.models import DailySummary, DashboardCache, DebtSnapshot, MonthlySummary, ReportExportJob, WarehouseSnapshot


class Command(BaseCommand):
    help = 'Phase 10 status tekshiruvi.'

    def handle(self, *args, **options):
        self.stdout.write('Control Panel Phase 10 status')
        self.stdout.write(f'Daily summaries: {DailySummary.objects.count()}')
        self.stdout.write(f'Monthly summaries: {MonthlySummary.objects.count()}')
        self.stdout.write(f'Warehouse snapshots: {WarehouseSnapshot.objects.count()}')
        self.stdout.write(f'Debt snapshots: {DebtSnapshot.objects.count()}')
        self.stdout.write(f'Dashboard cache rows: {DashboardCache.objects.count()}')
        self.stdout.write(f'Queued exports: {ReportExportJob.objects.filter(status="queued").count()}')
        self.stdout.write(f'Done exports: {ReportExportJob.objects.filter(status="done").count()}')
