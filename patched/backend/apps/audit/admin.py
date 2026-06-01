from django.contrib import admin
from .models import AuditLog
@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at','action','entity_type','entity_id','source','user_id_snapshot')
    search_fields = ('action','entity_type','entity_id','note')
    list_filter = ('source','action','created_at')
    readonly_fields = [f.name for f in AuditLog._meta.fields]
