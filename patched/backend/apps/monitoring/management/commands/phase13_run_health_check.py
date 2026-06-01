from django.core.management.base import BaseCommand

from apps.monitoring.services import run_health_check


class Command(BaseCommand):
    help = 'Phase 13 health check: database, disk, systemd services, monitoring records.'

    def handle(self, *args, **options):
        run = run_health_check()
        self.stdout.write(self.style.SUCCESS(f'Health check #{run.id}: {run.status} | warnings={run.warnings_count} errors={run.errors_count} duration={run.duration_ms}ms'))
