from django.contrib import admin
from .models import BackupLog


@admin.register(BackupLog)
class BackupLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'backup_type', 'status', 'file_name', 'size_mb', 'is_manual', 'downloaded_at')
    list_filter = ('backup_type', 'status', 'is_manual')
    search_fields = ('file_name', 'file_path', 'checksum_sha256', 'error_message')
    readonly_fields = ('created_at', 'updated_at', 'checksum_sha256', 'file_size', 'disk_free_bytes')
