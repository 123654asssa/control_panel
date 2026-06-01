from django.contrib import admin
from .models import DailySummary, DashboardCache, DebtSnapshot, MonthlySummary, ReportExportJob, WarehouseSnapshot

@admin.register(ReportExportJob)
class ReportExportJobAdmin(admin.ModelAdmin):
    list_display = ('id','title','report_type','format','status','period_label','rows_count','created_at','finished_at')
    list_filter = ('status','format','report_type')
    search_fields = ('title','file_path','error_message')
    readonly_fields = ('created_at','updated_at','started_at','finished_at')

@admin.register(DailySummary)
class DailySummaryAdmin(admin.ModelAdmin):
    list_display = ('date','total_stock_in_qty','total_stock_out_qty','total_sales_amount','total_money_in','total_money_out','pending_approvals_count')
    date_hierarchy = 'date'

@admin.register(MonthlySummary)
class MonthlySummaryAdmin(admin.ModelAdmin):
    list_display = ('year','month','total_stock_in_qty','total_stock_out_qty','total_sales_amount','total_money_in','total_money_out')
    list_filter = ('year','month')

@admin.register(WarehouseSnapshot)
class WarehouseSnapshotAdmin(admin.ModelAdmin):
    list_display = ('date','warehouse_name','product_name','quantity','unit_symbol')
    list_filter = ('date','warehouse_name')
    search_fields = ('warehouse_name','product_name')

@admin.register(DebtSnapshot)
class DebtSnapshotAdmin(admin.ModelAdmin):
    list_display = ('date','partner_name','we_owe_amount','they_owe_amount','overdue_amount')
    list_filter = ('date',)
    search_fields = ('partner_name',)

@admin.register(DashboardCache)
class DashboardCacheAdmin(admin.ModelAdmin):
    list_display = ('cache_key','period_label','date_from','date_to','valid_until','updated_at')
    search_fields = ('cache_key','period_label')
