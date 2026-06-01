from django.contrib import admin

from .models import ErrorEvent, HealthCheckRun, ServiceStatus, SystemMetricSnapshot


@admin.register(HealthCheckRun)
class HealthCheckRunAdmin(admin.ModelAdmin):
    list_display = ('started_at', 'status', 'warnings_count', 'errors_count', 'duration_ms')
    list_filter = ('status',)
    search_fields = ('status',)
    readonly_fields = ('started_at', 'finished_at', 'duration_ms', 'checks', 'created_at')


@admin.register(ServiceStatus)
class ServiceStatusAdmin(admin.ModelAdmin):
    list_display = ('name', 'display_name', 'status', 'checked_at')
    list_filter = ('status',)
    search_fields = ('name', 'display_name', 'message')


@admin.register(ErrorEvent)
class ErrorEventAdmin(admin.ModelAdmin):
    list_display = ('last_seen_at', 'severity', 'source', 'title', 'count', 'status')
    list_filter = ('severity', 'source', 'status')
    search_fields = ('title', 'message', 'path', 'fingerprint')
    readonly_fields = ('first_seen_at', 'last_seen_at', 'fingerprint', 'count')


@admin.register(SystemMetricSnapshot)
class SystemMetricSnapshotAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'disk_used_percent', 'disk_free_mb', 'backup_dir_mb', 'media_dir_mb', 'logs_dir_mb')
    readonly_fields = ('created_at',)
