from django.core.management.base import BaseCommand
from apps.backups.services import cleanup_old_backups, create_database_backup


class Command(BaseCommand):
    help = 'Phase 11: har kungi siqilgan database backup yaratadi va eski backuplarni retention bo‘yicha tozalaydi.'

    def handle(self, *args, **options):
        log = create_database_backup(manual=False, note='Scheduler/cron orqali avtomatik daily DB backup')
        result = cleanup_old_backups()
        self.stdout.write(self.style.SUCCESS(f'Database backup: {log.file_name} ({log.file_size} bytes)'))
        self.stdout.write(f"Retention removed: {result['removed_count']}")
