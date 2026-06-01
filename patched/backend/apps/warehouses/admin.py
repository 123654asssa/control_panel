from django.contrib import admin
from .models import Warehouse

@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name','type','responsible_employee','status')
    list_filter = ('type','status')
    search_fields = ('name','location','responsible_employee__full_name')
