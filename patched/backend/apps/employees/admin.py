from django.contrib import admin
from .models import Employee, TelegramAccount, BotButtonPermission

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'position', 'role', 'language', 'status', 'can_use_bot', 'can_use_web')
    list_filter = ('status', 'language', 'can_use_bot', 'can_use_web', 'role')
    search_fields = ('full_name', 'phone', 'position')
    autocomplete_fields = ('role',)

@admin.register(TelegramAccount)
class TelegramAccountAdmin(admin.ModelAdmin):
    list_display = ('telegram_id', 'employee', 'username', 'is_allowed', 'last_seen_at', 'blocked_at')
    list_filter = ('is_allowed', 'blocked_at')
    search_fields = ('telegram_id', 'username', 'employee__full_name', 'first_name', 'last_name')
    autocomplete_fields = ('employee',)

@admin.register(BotButtonPermission)
class BotButtonPermissionAdmin(admin.ModelAdmin):
    list_display = ('role', 'code', 'title_uz', 'title_ru', 'is_active', 'sort_order')
    list_filter = ('role', 'is_active')
    search_fields = ('code', 'title_uz', 'title_ru', 'role__name_uz')
    ordering = ('role__name_uz', 'sort_order', 'id')
