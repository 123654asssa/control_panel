from django.contrib import admin
from .models import Product, ProductAlias, Unit, UnitConversion

@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ('code','name_uz','symbol','is_base','status')
    search_fields = ('code','name_uz','name_ru','symbol')
    list_filter = ('is_base','status')

class ProductAliasInline(admin.TabularInline):
    model = ProductAlias
    extra = 0
    readonly_fields = ('normalized_alias',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name_uz','name_ru','type','default_unit','min_stock_quantity','status')
    list_filter = ('type','status','default_unit')
    search_fields = ('name_uz','name_ru','normalized_name','aliases__alias')
    readonly_fields = ('normalized_name',)
    inlines = [ProductAliasInline]

@admin.register(ProductAlias)
class ProductAliasAdmin(admin.ModelAdmin):
    list_display = ('alias','product','language','normalized_alias')
    search_fields = ('alias','normalized_alias','product__name_uz')
    readonly_fields = ('normalized_alias',)

@admin.register(UnitConversion)
class UnitConversionAdmin(admin.ModelAdmin):
    list_display = ('from_unit','to_unit','multiplier')
    search_fields = ('from_unit__code','to_unit__code')
