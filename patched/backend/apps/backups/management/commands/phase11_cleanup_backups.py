from django.core.management.base import BaseCommand
from apps.backups.services import cleanup_old_backups


class Command(BaseCommand):
    help = 'Phase 11: eski backup fayllarini retention bo‘yicha tozalaydi.'

    def handle(self, *args, **options):
        result = cleanup_old_backups()
        self.stdout.write(self.style.SUCCESS(f"Removed: {result['removed_count']}"))
        for item in result['removed_files'][:30]:
            self.stdout.write(item)
