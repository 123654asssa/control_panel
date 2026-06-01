from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel


class BackupLog(TimeStampedModel):
    backup_type = models.CharField(max_length=60, db_index=True)
    file_path = models.TextField(blank=True)
    file_name = models.CharField(max_length=255, blank=True)
    file_size = models.BigIntegerField(default=0)
    checksum_sha256 = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=40, default='pending', db_index=True)
    is_manual = models.BooleanField(default=False, db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    downloaded_at = models.DateTimeField(null=True, blank=True)
    disk_free_bytes = models.BigIntegerField(default=0)
    note = models.TextField(blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['backup_type', 'status']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.backup_type} {self.status}'

    @property
    def size_mb(self):
        return round((self.file_size or 0) / 1024 / 1024, 2)

    @property
    def exists_on_disk(self):
        from pathlib import Path
        return bool(self.file_path and Path(self.file_path).exists())

    def mark_downloaded(self):
        self.downloaded_at = timezone.now()
        self.save(update_fields=['downloaded_at', 'updated_at'])
