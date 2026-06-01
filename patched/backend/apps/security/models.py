from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel


class SecurityEvent(TimeStampedModel):
    SEVERITY_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
    ]
    SOURCE_CHOICES = [
        ('web', 'Web'),
        ('telegram_bot', 'Telegram bot'),
        ('system', 'System'),
    ]

    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='info', db_index=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='web', db_index=True)
    event_type = models.CharField(max_length=120, db_index=True)
    title = models.CharField(max_length=220)
    message = models.TextField(blank=True)
    user_id_snapshot = models.IntegerField(null=True, blank=True, db_index=True)
    employee_id_snapshot = models.IntegerField(null=True, blank=True, db_index=True)
    telegram_id_snapshot = models.BigIntegerField(null=True, blank=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    is_resolved = models.BooleanField(default=False, db_index=True)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_security_events')
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event_type', 'created_at']),
            models.Index(fields=['severity', 'is_resolved']),
            models.Index(fields=['telegram_id_snapshot', 'created_at']),
        ]

    def __str__(self):
        return f'{self.severity.upper()} {self.event_type}: {self.title}'

    def resolve(self, user=None):
        self.is_resolved = True
        self.resolved_by = user
        self.resolved_at = timezone.now()
        self.save(update_fields=['is_resolved', 'resolved_by', 'resolved_at', 'updated_at'])


class LoginAttempt(TimeStampedModel):
    username = models.CharField(max_length=180, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    user_agent = models.TextField(blank=True)
    user_id_snapshot = models.IntegerField(null=True, blank=True, db_index=True)
    was_successful = models.BooleanField(default=False, db_index=True)
    failure_reason = models.CharField(max_length=180, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['username', 'created_at']),
            models.Index(fields=['ip_address', 'created_at']),
            models.Index(fields=['was_successful', 'created_at']),
        ]

    def __str__(self):
        return f'{self.username} {"OK" if self.was_successful else "FAILED"}'


class UserTwoFactor(TimeStampedModel):
    METHOD_CHOICES = [
        ('disabled', 'Disabled'),
        ('telegram_otp', 'Telegram OTP'),
        ('app_otp', 'Authenticator app'),
    ]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='two_factor')
    method = models.CharField(max_length=30, choices=METHOD_CHOICES, default='disabled')
    is_enabled = models.BooleanField(default=False, db_index=True)
    last_code_hash = models.CharField(max_length=180, blank=True)
    code_expires_at = models.DateTimeField(null=True, blank=True)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    fail_count = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['user__username']

    def __str__(self):
        return f'{self.user.username} 2FA {"ON" if self.is_enabled else "OFF"}'

    def set_code(self, raw_code: str, ttl_minutes: int = 5):
        self.last_code_hash = make_password(raw_code)
        self.code_expires_at = timezone.now() + timezone.timedelta(minutes=ttl_minutes)
        self.last_sent_at = timezone.now()
        self.fail_count = 0
        self.save(update_fields=['last_code_hash', 'code_expires_at', 'last_sent_at', 'fail_count', 'updated_at'])

    def verify_code(self, raw_code: str) -> bool:
        now = timezone.now()
        if self.locked_until and self.locked_until > now:
            return False
        if not self.last_code_hash or not self.code_expires_at or self.code_expires_at < now:
            return False
        ok = check_password(raw_code, self.last_code_hash)
        if ok:
            self.last_code_hash = ''
            self.code_expires_at = None
            self.fail_count = 0
            self.save(update_fields=['last_code_hash', 'code_expires_at', 'fail_count', 'updated_at'])
            return True
        self.fail_count += 1
        if self.fail_count >= 5:
            self.locked_until = now + timezone.timedelta(minutes=15)
        self.save(update_fields=['fail_count', 'locked_until', 'updated_at'])
        return False


class SecuritySetting(TimeStampedModel):
    key = models.SlugField(unique=True)
    value = models.CharField(max_length=500, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['key']

    def __str__(self):
        return self.key
