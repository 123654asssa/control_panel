from django.contrib import admin
from .models import LoginAttempt, SecurityEvent, SecuritySetting, UserTwoFactor


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'severity', 'source', 'event_type', 'title', 'is_resolved')
    search_fields = ('event_type', 'title', 'message', 'telegram_id_snapshot')
    list_filter = ('severity', 'source', 'event_type', 'is_resolved', 'created_at')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'username', 'ip_address', 'was_successful', 'failure_reason')
    search_fields = ('username', 'ip_address', 'failure_reason')
    list_filter = ('was_successful', 'created_at')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(UserTwoFactor)
class UserTwoFactorAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_enabled', 'method', 'last_sent_at', 'locked_until')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    list_filter = ('is_enabled', 'method')


@admin.register(SecuritySetting)
class SecuritySettingAdmin(admin.ModelAdmin):
    list_display = ('key', 'value')
    search_fields = ('key', 'description')
