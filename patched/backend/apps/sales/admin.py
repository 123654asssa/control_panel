from django.contrib import admin
from .models import Sale

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('sale_number','customer','product','quantity','unit','total_amount','paid_amount','debt_amount','currency','status','is_high_value','created_at')
    search_fields = ('sale_number','customer__name','product__name_uz')
    list_filter = ('sale_type','status','currency','payment_type','is_high_value')
