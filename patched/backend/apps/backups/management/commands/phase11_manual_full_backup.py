from django.core.management.base import BaseCommand
from apps.backups.services import create_full_backup


class Command(BaseCommand):
    help = 'Phase 11: qo‘lda to‘liq backup yaratadi.'

    def handle(self, *args, **options):
        log = create_full_backup(note='CLI orqali manual full backup')
        self.stdout.write(self.style.SUCCESS(f'Full backup: {log.file_name} ({log.file_size} bytes)'))
