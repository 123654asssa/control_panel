import hashlib
import os
import shutil
import subprocess
import sys
import time
import traceback as traceback_module
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.utils import timezone

from .models import ErrorEvent, HealthCheckRun, ServiceStatus, SystemMetricSnapshot


def _safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default


def directory_size_mb(path):
    root = Path(path)
    if not root.exists():
        return 0
    total = 0
    for base, _, files in os.walk(root):
        for name in files:
            try:
                total += (Path(base) / name).stat().st_size
            except OSError:
                continue
    return round(total / 1024 / 1024)


def get_project_root():
    # settings.BASE_DIR points to /var/www/control-panel/backend in Phase 1 skeleton.
    base = Path(settings.BASE_DIR)
    if base.name == 'backend':
        return base.parent
    return base


def get_client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def make_fingerprint(title, source='system', path='', exc_class=''):
    raw = f'{source}|{title}|{path}|{exc_class}'
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:64]


def record_error(*, title, message='', severity=ErrorEvent.SEVERITY_ERROR, source=ErrorEvent.SOURCE_SYSTEM,
                 traceback='', path='', method='', user_id=None, ip_address=None, user_agent='', metadata=None,
                 fingerprint=None):
    metadata = metadata or {}
    fingerprint = fingerprint or make_fingerprint(title, source, path, metadata.get('exception_class', ''))
    now = timezone.now()
    try:
        event = ErrorEvent.objects.filter(fingerprint=fingerprint, status=ErrorEvent.STATUS_OPEN).first()
        if event:
            event.count += 1
            event.last_seen_at = now
            event.message = message or event.message
            event.traceback = traceback or event.traceback
            event.metadata = {**(event.metadata or {}), **metadata}
            event.save(update_fields=['count', 'last_seen_at', 'message', 'traceback', 'metadata'])
            return event
        return ErrorEvent.objects.create(
            severity=severity,
            source=source,
            title=title[:255],
            message=message,
            traceback=traceback,
            path=path[:500],
            method=method[:12],
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata,
            fingerprint=fingerprint,
            first_seen_at=now,
            last_seen_at=now,
        )
    except Exception:
        # Monitoring must never break the original request or command.
        return None


def record_exception(exc, request=None, source=ErrorEvent.SOURCE_WEB):
    tb = ''.join(traceback_module.format_exception(type(exc), exc, exc.__traceback__))
    path = ''
    method = ''
    user_id = None
    ip_address = None
    user_agent = ''
    if request is not None:
        path = getattr(request, 'path', '') or ''
        method = getattr(request, 'method', '') or ''
        user = getattr(request, 'user', None)
        if getattr(user, 'is_authenticated', False):
            user_id = getattr(user, 'id', None)
        ip_address = get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
    return record_error(
        title=f'{type(exc).__name__}: {str(exc)[:180]}',
        message=str(exc),
        severity=ErrorEvent.SEVERITY_CRITICAL,
        source=source,
        traceback=tb,
        path=path,
        method=method,
        user_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={'exception_class': type(exc).__name__},
    )


def check_database():
    start = time.monotonic()
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        elapsed_ms = round((time.monotonic() - start) * 1000)
        return {'status': 'ok', 'message': f'Database OK ({elapsed_ms} ms)', 'elapsed_ms': elapsed_ms}
    except Exception as exc:
        return {'status': 'critical', 'message': f'Database error: {exc}', 'elapsed_ms': 0}


def check_disk():
    project_root = get_project_root()
    try:
        usage = shutil.disk_usage(project_root)
        total_mb = round(usage.total / 1024 / 1024)
        used_mb = round(usage.used / 1024 / 1024)
        free_mb = round(usage.free / 1024 / 1024)
        used_percent = round((usage.used / usage.total) * 100, 2) if usage.total else 0
        warn_percent = getattr(settings, 'MONITORING_DISK_WARN_PERCENT', 85)
        critical_percent = getattr(settings, 'MONITORING_DISK_CRITICAL_PERCENT', 95)
        status = 'ok'
        if used_percent >= critical_percent:
            status = 'critical'
        elif used_percent >= warn_percent:
            status = 'warning'
        return {
            'status': status,
            'message': f'Disk used {used_percent}% ({free_mb} MB free)',
            'total_mb': total_mb,
            'used_mb': used_mb,
            'free_mb': free_mb,
            'used_percent': used_percent,
            'backup_dir_mb': directory_size_mb(project_root / 'backups'),
            'media_dir_mb': directory_size_mb(project_root / 'backend' / 'media'),
            'logs_dir_mb': directory_size_mb(project_root / 'logs'),
        }
    except Exception as exc:
        return {'status': 'critical', 'message': f'Disk check error: {exc}'}


def _systemctl_status(service_name):
    if shutil.which('systemctl') is None:
        return {'status': 'unknown', 'message': 'systemctl topilmadi'}
    try:
        proc = subprocess.run(
            ['systemctl', 'is-active', service_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5,
        )
        state = (proc.stdout or proc.stderr).strip()
        if proc.returncode == 0 and state == 'active':
            return {'status': 'ok', 'message': 'active'}
        if state in {'inactive', 'failed'}:
            return {'status': 'critical', 'message': state}
        return {'status': 'warning', 'message': state or 'unknown'}
    except Exception as exc:
        return {'status': 'unknown', 'message': str(exc)}


def check_services():
    names = getattr(settings, 'MONITORING_SYSTEMD_SERVICES', [
        'control-panel-web',
        'control-panel-bot',
        'control-panel-worker',
        'control-panel-scheduler',
        'control-panel-backup-daily.timer',
    ])
    result = {}
    for name in names:
        result[name] = _systemctl_status(name)
    return result


def run_health_check():
    start_ts = timezone.now()
    start = time.monotonic()
    checks = {}
    warnings = 0
    errors = 0

    checks['database'] = check_database()
    checks['disk'] = check_disk()
    checks['services'] = check_services()

    flat_items = [checks['database'], checks['disk'], *checks['services'].values()]
    for item in flat_items:
        if item.get('status') == 'critical':
            errors += 1
        elif item.get('status') == 'warning':
            warnings += 1

    status = 'ok'
    if errors:
        status = 'critical'
    elif warnings:
        status = 'warning'

    finished = timezone.now()
    duration_ms = round((time.monotonic() - start) * 1000)
    run = HealthCheckRun.objects.create(
        status=status,
        started_at=start_ts,
        finished_at=finished,
        duration_ms=duration_ms,
        checks=checks,
        warnings_count=warnings,
        errors_count=errors,
    )

    db = checks['database']
    ServiceStatus.objects.update_or_create(
        name='database',
        defaults={'display_name': 'PostgreSQL database', 'status': db['status'], 'message': db.get('message', ''), 'metadata': db, 'checked_at': finished},
    )
    disk = checks['disk']
    ServiceStatus.objects.update_or_create(
        name='disk',
        defaults={'display_name': 'Server disk', 'status': disk['status'], 'message': disk.get('message', ''), 'metadata': disk, 'checked_at': finished},
    )
    for name, info in checks['services'].items():
        ServiceStatus.objects.update_or_create(
            name=name,
            defaults={'display_name': name, 'status': info.get('status', 'unknown'), 'message': info.get('message', ''), 'metadata': info, 'checked_at': finished},
        )

    if 'total_mb' in disk:
        SystemMetricSnapshot.objects.create(
            disk_total_mb=_safe_int(disk.get('total_mb')),
            disk_used_mb=_safe_int(disk.get('used_mb')),
            disk_free_mb=_safe_int(disk.get('free_mb')),
            disk_used_percent=disk.get('used_percent') or 0,
            backup_dir_mb=_safe_int(disk.get('backup_dir_mb')),
            media_dir_mb=_safe_int(disk.get('media_dir_mb')),
            logs_dir_mb=_safe_int(disk.get('logs_dir_mb')),
            metadata={'run_id': run.id},
        )

    if status != 'ok':
        record_error(
            title='Health check warning/critical',
            message=f'Health check status: {status}. Warnings: {warnings}. Errors: {errors}.',
            severity=ErrorEvent.SEVERITY_CRITICAL if errors else ErrorEvent.SEVERITY_WARNING,
            source=ErrorEvent.SOURCE_SYSTEM,
            metadata={'run_id': run.id, 'checks': checks},
            fingerprint=make_fingerprint('phase13-health-check', 'system', '', status),
        )
    return run
