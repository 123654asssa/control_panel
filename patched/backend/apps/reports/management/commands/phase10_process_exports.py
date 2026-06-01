from django.core.management.base import BaseCommand
from apps.reports.services import process_queued_exports


class Command(BaseCommand):
    help = 'Phase 10: navbatdagi Excel/PDF export joblarni tayyorlaydi.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=5)

    def handle(self, *args, **options):
        jobs = process_queued_exports(limit=max(options['limit'], 1))
        if not jobs:
            self.stdout.write('Queued export job yo‘q.')
            return
        for job in jobs:
            if job.status == 'done':
                self.stdout.write(self.style.SUCCESS(f'#{job.id} DONE: {job.file_path} ({job.rows_count} rows)'))
            else:
                self.stdout.write(self.style.ERROR(f'#{job.id} FAILED: {job.error_message}'))
