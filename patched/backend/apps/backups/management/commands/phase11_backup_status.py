from django.core.management.base import BaseCommand
from apps.backups.services import backup_health, human_bytes


class Command(BaseCommand):
    help = 'Phase 11: backup holati, disk joyi va eslatmalarni ko‘rsatadi.'

    def handle(self, *args, **options):
        health = backup_health()
        disk = health['disk']
        self.stdout.write('Control Panel Phase 11 backup status')
        self.stdout.write(f"Disk: total={human_bytes(disk.total)} used={disk.used_percent}% free={human_bytes(disk.free)} ({disk.free_percent}%)")
        last_db = health['last_db']
        last_full = health['last_full']
        self.stdout.write(f"Last DB backup: {last_db.created_at if last_db else 'yo‘q'}")
        self.stdout.write(f"Last full backup: {last_full.created_at if last_full else 'yo‘q'}")
        if health['alerts']:
            self.stdout.write(self.style.WARNING('Alerts:'))
            for alert in health['alerts']:
                self.stdout.write(self.style.WARNING(f'- {alert}'))
        else:
            self.stdout.write(self.style.SUCCESS('Alerts: yo‘q'))
