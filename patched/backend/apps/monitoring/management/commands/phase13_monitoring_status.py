from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.monitoring.models import ErrorEvent, HealthCheckRun, ServiceStatus, SystemMetricSnapshot


class Command(BaseCommand):
    help = 'Phase 13 monitoring status summary.'

    def handle(self, *args, **options):
        latest = HealthCheckRun.objects.first()
        open_errors = ErrorEvent.objects.filter(status=ErrorEvent.STATUS_OPEN).count()
        critical_errors = ErrorEvent.objects.filter(status=ErrorEvent.STATUS_OPEN, severity=ErrorEvent.SEVERITY_CRITICAL).count()
        services = ServiceStatus.objects.all()
        latest_metric = SystemMetricSnapshot.objects.first()
        self.stdout.write('Control Panel Phase 13 monitoring status')
        self.stdout.write(f'Now: {timezone.now():%Y-%m-%d %H:%M:%S}')
        self.stdout.write(f'Latest health check: {latest.status if latest else "none"}')
        self.stdout.write(f'Open errors: {open_errors} | Critical: {critical_errors}')
        if latest_metric:
            self.stdout.write(f'Disk used: {latest_metric.disk_used_percent}% | free: {latest_metric.disk_free_mb} MB')
        self.stdout.write('Services:')
        for service in services:
            self.stdout.write(f' - {service.name}: {service.status} ({service.message})')
