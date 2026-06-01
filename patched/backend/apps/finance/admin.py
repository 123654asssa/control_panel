from django.contrib import admin
from .models import MoneyTransaction

@admin.register(MoneyTransaction)
class MoneyTransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_number','type','amount','currency','partner','employee','status','is_high_value','created_at')
    search_fields = ('transaction_number','partner__name','employee__full_name','description')
    list_filter = ('type','status','currency','is_high_value','payment_method')
