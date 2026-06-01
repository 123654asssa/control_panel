from django.contrib import admin
from .models import Debt, DebtPayment

@admin.register(Debt)
class DebtAdmin(admin.ModelAdmin):
    list_display = ('debt_number','debt_type','partner','total_amount','paid_amount','remaining_amount','currency','due_date','status')
    search_fields = ('debt_number','partner__name')
    list_filter = ('debt_type','status','currency')

@admin.register(DebtPayment)
class DebtPaymentAdmin(admin.ModelAdmin):
    list_display = ('debt','amount','currency','payment_method','employee','status','created_at')
    list_filter = ('status','currency','payment_method')
