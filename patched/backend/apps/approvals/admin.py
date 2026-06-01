from django.contrib import admin
from .models import Approval

@admin.register(Approval)
class ApprovalAdmin(admin.ModelAdmin):
    list_display = ('approval_number','entity_type','entity_id','status','priority','is_high_value','amount','currency','created_at')
    list_filter = ('status','entity_type','priority','is_high_value','currency')
    search_fields = ('approval_number','title','entity_id','comment')
    readonly_fields = ('approval_number','created_at','updated_at','approved_at')
