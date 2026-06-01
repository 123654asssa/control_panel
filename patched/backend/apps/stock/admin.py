from django.contrib import admin
from .models import StockEntry, StockOutput, StockLedger

@admin.register(StockEntry)
class StockEntryAdmin(admin.ModelAdmin):
    list_display = ('entry_number','product','warehouse','base_quantity','base_unit','total_amount','currency','status','is_high_value','created_at')
    list_filter = ('status','is_high_value','currency','payment_type','warehouse','product')
    search_fields = ('entry_number','supplier_name','vehicle_number','document_number','product__name_uz')
    readonly_fields = ('base_quantity','base_unit','total_amount','debt_amount','is_high_value','approved_at')

@admin.register(StockOutput)
class StockOutputAdmin(admin.ModelAdmin):
    list_display = ('output_number','product','warehouse','base_quantity','base_unit','output_type','status','created_at')
    list_filter = ('status','output_type','warehouse','product')
    search_fields = ('output_number','receiver_name','purpose','product__name_uz')
    readonly_fields = ('base_quantity','base_unit','approved_at')

@admin.register(StockLedger)
class StockLedgerAdmin(admin.ModelAdmin):
    list_display = ('product','warehouse','direction','operation_type','base_quantity','base_unit','source_type','source_id','created_at')
    list_filter = ('direction','operation_type','warehouse','product','status')
    search_fields = ('source_type','source_id','product__name_uz','warehouse__name')
