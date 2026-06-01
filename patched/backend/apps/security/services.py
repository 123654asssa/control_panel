from __future__ import annotations

import secrets
from dataclasses import dataclass
from typing import Optional

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.audit.models import AuditLog
from .models import LoginAttempt, SecurityEvent, UserTwoFactor

User = get_user_model()


def get_client_ip(request) -> Optional[str]:
    if request is None:
        return None
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def get_user_agent(request) -> str:
    if request is None:
        return ''
    return request.META.get('HTTP_USER_AGENT', '')[:1500]


def create_security_event(
    *,
    event_type: str,
    title: str,
    message: str = '',
    severity: str = 'info',
    source: str = 'system',
    request=None,
    user=None,
    employee_id=None,
    telegram_id=None,
    metadata=None,
) -> SecurityEvent:
    event = SecurityEvent.objects.create(
        event_type=event_type,
        title=title,
        message=message,
        severity=severity,
        source=source,
        user_id_snapshot=getattr(user, 'id', None),
        employee_id_snapshot=employee_id,
        telegram_id_snapshot=telegram_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        metadata=metadata or {},
    )
    try:
        AuditLog.objects.create(
            user_id_snapshot=getattr(user, 'id', None),
            employee_id_snapshot=employee_id,
            telegram_id_snapshot=telegram_id,
            action=f'security_{event_type}',
            entity_type='security_event',
            entity_id=str(event.id),
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
            source=source if source in {'web', 'telegram_bot', 'system'} else 'system',
            note=title,
            new_values=metadata or {},
        )
    except Exception:
        pass
    return event


def get_lock_minutes() -> int:
    return int(getattr(settings, 'SECURITY_LOGIN_LOCK_MINUTES', 15))


def get_max_failed_attempts() -> int:
    return int(getattr(settings, 'SECURITY_LOGIN_MAX_FAILED_ATTEMPTS', 5))


def user_lock_status(user) -> tuple[bool, Optional[int]]:
    try:
        profile = user.profile
    except Exception:
        return False, None
    if profile.locked_until and profile.locked_until > timezone.now():
        remaining = int((profile.locked_until - timezone.now()).total_seconds())
        return True, max(remaining, 1)
    return False, None


def record_login_failure(username: str, request=None, reason: str = 'invalid_credentials'):
    username = (username or '').strip()[:180]
    user = User.objects.filter(username__iexact=username).first() if username else None
    LoginAttempt.objects.create(
        username=username or 'unknown',
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        user_id_snapshot=user.id if user else None,
        was_successful=False,
        failure_reason=reason,
    )
    if user:
        try:
            profile = user.profile
            profile.failed_login_count = (profile.failed_login_count or 0) + 1
            if profile.failed_login_count >= get_max_failed_attempts():
                profile.locked_until = timezone.now() + timezone.timedelta(minutes=get_lock_minutes())
                create_security_event(
                    event_type='user_locked_after_failed_login',
                    title=f'Login vaqtincha bloklandi: {user.username}',
                    message=f'{profile.failed_login_count} marta noto‘g‘ri parol kiritildi.',
                    severity='critical',
                    source='web',
                    request=request,
                    user=user,
                    metadata={'failed_login_count': profile.failed_login_count, 'locked_until': profile.locked_until.isoformat()},
                )
            profile.save(update_fields=['failed_login_count', 'locked_until', 'updated_at'])
        except Exception:
            pass
    else:
        create_security_event(
            event_type='unknown_username_login_attempt',
            title='Noma’lum login bilan kirish urunishi',
            message=f'Username: {username or "—"}',
            severity='warning',
            source='web',
            request=request,
            metadata={'username': username},
        )


def record_login_success(user, request=None):
    LoginAttempt.objects.create(
        username=user.username,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        user_id_snapshot=user.id,
        was_successful=True,
    )
    try:
        profile = user.profile
        profile.failed_login_count = 0
        profile.locked_until = None
        profile.save(update_fields=['failed_login_count', 'locked_until', 'updated_at'])
    except Exception:
        pass
    create_security_event(
        event_type='login_success',
        title=f'Web login: {user.username}',
        severity='info',
        source='web',
        request=request,
        user=user,
    )


def should_require_2fa(user) -> bool:
    try:
        if user.two_factor.is_enabled:
            return True
    except UserTwoFactor.DoesNotExist:
        pass
    if not getattr(settings, 'SECURITY_SUPERADMIN_2FA_REQUIRED', False):
        return False
    if user.is_superuser:
        return True
    try:
        return bool(user.profile.role and user.profile.role.code in {'super_admin', 'admin', 'director'})
    except Exception:
        return False


def generate_otp_for_user(user) -> str:
    raw = ''.join(str(secrets.randbelow(10)) for _ in range(6))
    obj, _ = UserTwoFactor.objects.get_or_create(user=user)
    obj.is_enabled = obj.is_enabled or should_require_2fa(user)
    obj.method = obj.method if obj.method != 'disabled' else 'telegram_otp'
    obj.save(update_fields=['is_enabled', 'method', 'updated_at'])
    obj.set_code(raw, ttl_minutes=int(getattr(settings, 'SECURITY_2FA_CODE_TTL_MINUTES', 5)))
    create_security_event(
        event_type='two_factor_code_generated',
        title=f'2FA kod yaratildi: {user.username}',
        severity='warning',
        source='web',
        user=user,
        metadata={'method': obj.method, 'ttl_minutes': getattr(settings, 'SECURITY_2FA_CODE_TTL_MINUTES', 5)},
    )
    return raw


def record_unknown_telegram_access(*, telegram_id: int, username: str = '', first_name: str = '', last_name: str = ''):
    event = create_security_event(
        event_type='telegram_unknown_id',
        title='Noma’lum Telegram ID botga yozdi',
        message=f'Telegram ID: {telegram_id}; username={username}; first_name={first_name}; last_name={last_name}',
        severity='critical',
        source='telegram_bot',
        telegram_id=telegram_id,
        metadata={'username': username, 'first_name': first_name, 'last_name': last_name},
    )
    return event


def get_security_overview():
    now = timezone.now()
    day_ago = now - timezone.timedelta(days=1)
    return {
        'critical_open': SecurityEvent.objects.filter(severity='critical', is_resolved=False).count(),
        'warning_open': SecurityEvent.objects.filter(severity='warning', is_resolved=False).count(),
        'unknown_telegram_24h': SecurityEvent.objects.filter(event_type='telegram_unknown_id', created_at__gte=day_ago).count(),
        'failed_login_24h': LoginAttempt.objects.filter(was_successful=False, created_at__gte=day_ago).count(),
        'locked_users': User.objects.filter(profile__locked_until__gt=now).count(),
        'two_factor_enabled': UserTwoFactor.objects.filter(is_enabled=True).count(),
    }
