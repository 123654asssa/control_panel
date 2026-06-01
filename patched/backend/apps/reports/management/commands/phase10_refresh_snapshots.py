from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.reports.services import refresh_daily_summary, refresh_monthly_summary, refresh_snapshots


class Command(BaseCommand):
    help = 'Phase 10: daily/monthly summary va snapshotlarni qayta hisoblaydi.'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=1, help='Oxirgi nechta kun summary qilinsin')
        parser.add_argument('--date', type=str, default='', help='Aniq sana: YYYY-MM-DD')
        parser.add_argument('--snapshots', action='store_true', help='Warehouse/debt snapshot ham yangilansin')

    def handle(self, *args, **options):
        today = timezone.localdate()
        if options['date']:
            from datetime import datetime
            days = [datetime.strptime(options['date'], '%Y-%m-%d').date()]
        else:
            count = max(options['days'], 1)
            days = [today - timedelta(days=i) for i in range(count)]

        touched_months = set()
        for d in days:
            ds = refresh_daily_summary(d)
            touched_months.add((d.year, d.month))
            self.stdout.write(self.style.SUCCESS(f'Daily summary: {ds.date}'))
            if options['snapshots']:
                counts = refresh_snapshots(d)
                self.stdout.write(self.style.SUCCESS(f"Snapshots: warehouse={counts['warehouse_snapshots']} debt={counts['debt_snapshots']}"))

        for year, month in touched_months:
            ms = refresh_monthly_summary(year, month)
            self.stdout.write(self.style.SUCCESS(f'Monthly summary: {ms.month:02d}.{ms.year}'))
