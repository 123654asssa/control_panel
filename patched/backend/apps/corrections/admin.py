from django.contrib import admin
from .models import CorrectionLedger, CorrectionRequest

@admin.register(CorrectionRequest)
class CorrectionRequestAdmin(admin.ModelAdmin):
    list_display = ('request_number','target_entity_type','target_entity_id','status','requires_domain_adjustment','requested_by_employee','approved_by','created_at')
    list_filter = ('status','requires_domain_adjustment','target_entity_type','created_at')
    search_fields = ('request_number','reason','target_entity_id')
    readonly_fields = ('request_number','old_data','created_at','updated_at')

@admin.register(CorrectionLedger)
class CorrectionLedgerAdmin(admin.ModelAdmin):
    list_display = ('ledger_number','domain','action','direction','target_entity_type','target_entity_id','amount','money_amount','currency','applied_by','created_at')
    list_filter = ('domain','action','direction','created_at')
    search_fields = ('ledger_number','target_entity_id','note')
    readonly_fields = ('ledger_number','old_values','new_values','delta_values','created_at','updated_at')
