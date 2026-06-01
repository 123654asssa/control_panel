from django.contrib import admin
from .models import Partner, PartnerAlias

@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('name','type','phone','inn','status','created_at')
    search_fields = ('name','normalized_name','phone','inn')
    list_filter = ('type','status')

@admin.register(PartnerAlias)
class PartnerAliasAdmin(admin.ModelAdmin):
    list_display = ('alias','partner','created_at')
    search_fields = ('alias','normalized_alias','partner__name')
