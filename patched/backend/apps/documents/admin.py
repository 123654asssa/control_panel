from django.contrib import admin
from .models import Attachment

@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ('id','entity_type','entity_id','document_type','filename','file_size','source','uploaded_by','is_required_for_high_value','is_deleted','created_at')
    list_filter = ('entity_type','document_type','source','is_required_for_high_value','is_deleted','created_at')
    search_fields = ('original_name','note','entity_id')
    readonly_fields = ('created_at','updated_at','deleted_at','file_size','content_type')
