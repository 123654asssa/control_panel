from django.contrib import admin
from .models import Role, Permission, RolePermission, UserProfile

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('code', 'name_uz', 'name_ru', 'is_system')
    search_fields = ('code', 'name_uz', 'name_ru')
    list_filter = ('is_system',)

@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('code', 'name_uz', 'module')
    search_fields = ('code', 'name_uz', 'name_ru', 'module')
    list_filter = ('module',)

@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ('role', 'permission')
    list_filter = ('role', 'permission__module')
    autocomplete_fields = ('role', 'permission')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'language', 'failed_login_count', 'locked_until', 'force_password_change')
    list_filter = ('role', 'language', 'force_password_change')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'phone')
    autocomplete_fields = ('role',)
