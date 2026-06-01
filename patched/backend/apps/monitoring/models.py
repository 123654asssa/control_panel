from django.conf import settings
from django.db import models
from django.utils import timezone


class HealthCheckRun(models.Model):
    STATUS_OK = 'ok'
    STATUS_WARNING = 'warning'
    STATUS_CRITICAL = 'critical'
    STATUS_CHOICES = [
        (STATUS_OK, 'OK'),
        (STATUS_WARNING, 'Warning'),
        (STATUS_CRITICAL, 'Critical'),
    ]

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OK, db_index=True)
    started_at = models.DateTimeField(default=timezone.now, db_index=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(default=0)
    checks = models.JSONField(default=dict, blank=True)
    warnings_count = models.PositiveIntegerField(default=0)
    errors_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['status', '-started_at']),
        ]

    def __str__(self):
        return f'{self.started_at:%Y-%m-%d %H:%M} — {self.status}'


class ServiceStatus(models.Model):
    STATUS_OK = 'ok'
    STATUS_WARNING = 'warning'
    STATUS_CRITICAL = 'critical'
    STATUS_UNKNOWN = 'unknown'
    STATUS_CHOICES = [
        (STATUS_OK, 'OK'),
        (STATUS_WARNING, 'Warning'),
        (STATUS_CRITICAL, 'Critical'),
        (STATUS_UNKNOWN, 'Unknown'),
    ]

    name = models.CharField(max_length=120, unique=True)
    display_name = models.CharField(max_length=180, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_UNKNOWN, db_index=True)
    message = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    checked_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        indexes = [models.Index(fields=['status', '-checked_at'])]

    def __str__(self):
        return f'{self.name}: {self.status}'


class ErrorEvent(models.Model):
    SEVERITY_INFO = 'info'
    SEVERITY_WARNING = 'warning'
    SEVERITY_ERROR = 'error'
    SEVERITY_CRITICAL = 'critical'
    SEVERITY_CHOICES = [
        (SEVERITY_INFO, 'Info'),
        (SEVERITY_WARNING, 'Warning'),
        (SEVERITY_ERROR, 'Error'),
        (SEVERITY_CRITICAL, 'Critical'),
    ]

    SOURCE_WEB = 'web'
    SOURCE_BOT = 'bot'
    SOURCE_SYSTEM = 'system'
    SOURCE_BACKUP = 'backup'
    SOURCE_SECURITY = 'security'
    SOURCE_WORKER = 'worker'
    SOURCE_CHOICES = [
        (SOURCE_WEB, 'Web'),
        (SOURCE_BOT, 'Bot'),
        (SOURCE_SYSTEM, 'System'),
        (SOURCE_BACKUP, 'Backup'),
        (SOURCE_SECURITY, 'Security'),
        (SOURCE_WORKER, 'Worker'),
    ]

    STATUS_OPEN = 'open'
    STATUS_RESOLVED = 'resolved'
    STATUS_IGNORED = 'ignored'
    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_RESOLVED, 'Resolved'),
        (STATUS_IGNORED, 'Ignored'),
    ]

    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default=SEVERITY_ERROR, db_index=True)
    source = models.CharField(max_length=30, choices=SOURCE_CHOICES, default=SOURCE_SYSTEM, db_index=True)
    title = models.CharField(max_length=255)
    fingerprint = models.CharField(max_length=128, db_index=True)
    message = models.TextField(blank=True)
    traceback = models.TextField(blank=True)
    path = models.CharField(max_length=500, blank=True)
    method = models.CharField(max_length=12, blank=True)
    user_id = models.PositiveIntegerField(null=True, blank=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    count = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN, db_index=True)
    first_seen_at = models.DateTimeField(default=timezone.now, db_index=True)
    last_seen_at = models.DateTimeField(default=timezone.now, db_index=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='resolved_error_events')
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_note = models.TextField(blank=True)

    class Meta:
        ordering = ['-last_seen_at']
        indexes = [
            models.Index(fields=['status', 'severity', '-last_seen_at']),
            models.Index(fields=['fingerprint', 'status']),
        ]

    def __str__(self):
        return f'{self.severity}: {self.title}'


class SystemMetricSnapshot(models.Model):
    disk_total_mb = models.PositiveIntegerField(default=0)
    disk_used_mb = models.PositiveIntegerField(default=0)
    disk_free_mb = models.PositiveIntegerField(default=0)
    disk_used_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    backup_dir_mb = models.PositiveIntegerField(default=0)
    media_dir_mb = models.PositiveIntegerField(default=0)
    logs_dir_mb = models.PositiveIntegerField(default=0)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['-created_at'])]

    def __str__(self):
        return f'{self.created_at:%Y-%m-%d %H:%M} — disk {self.disk_used_percent}%'
