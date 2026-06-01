from __future__ import annotations

import gzip
import hashlib
import os
import shutil
import subprocess
import tarfile
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Iterable, Optional

from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.utils import timezone

from .models import BackupLog


DAILY_RETENTION_DAYS = int(getattr(settings, 'BACKUP_DAILY_RETENTION_DAYS', 30))
MANUAL_FULL_KEEP = int(getattr(settings, 'BACKUP_MANUAL_FULL_KEEP', 10))
MONTHLY_KEEP = int(getattr(settings, 'BACKUP_MONTHLY_KEEP', 3))
DISK_WARN_PERCENT = int(getattr(settings, 'BACKUP_DISK_WARN_PERCENT', 15))


@dataclass(frozen=True)
class DiskInfo:
    total: int
    used: int
    free: int
    used_percent: float
    free_percent: float
    warning: bool


def backup_root() -> Path:
    root = Path(getattr(settings, 'BACKUP_DIR', settings.PROJECT_ROOT / 'backups'))
    root.mkdir(parents=True, exist_ok=True)
    for sub in ('daily', 'manual', 'monthly', 'tmp'):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def human_bytes(value: int) -> str:
    size = float(value or 0)
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024 or unit == 'TB':
            return f'{size:.1f} {unit}' if unit != 'B' else f'{int(size)} B'
        size /= 1024
    return f'{size:.1f} TB'


def disk_info(path: Optional[Path] = None) -> DiskInfo:
    target = Path(path or settings.PROJECT_ROOT)
    total, used, free = shutil.disk_usage(target)
    used_percent = (used / total * 100) if total else 0
    free_percent = (free / total * 100) if total else 0
    return DiskInfo(
        total=total,
        used=used,
        free=free,
        used_percent=round(used_percent, 2),
        free_percent=round(free_percent, 2),
        warning=free_percent < DISK_WARN_PERCENT,
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def _database_settings() -> dict:
    db = settings.DATABASES['default']
    return {
        'name': db.get('NAME'),
        'user': db.get('USER'),
        'password': db.get('PASSWORD'),
        'host': db.get('HOST') or '127.0.0.1',
        'port': str(db.get('PORT') or '5432'),
    }


def _write_pg_dump(destination: Path) -> None:
    db = _database_settings()
    pg_dump = shutil.which('pg_dump')
    if not pg_dump:
        raise RuntimeError('pg_dump topilmadi. postgresql-client paketini o‘rnating yoki fallback ishlatiladi.')
    env = os.environ.copy()
    if db['password']:
        env['PGPASSWORD'] = str(db['password'])
    cmd = [
        pg_dump,
        '--no-owner',
        '--no-privileges',
        '-h', str(db['host']),
        '-p', str(db['port']),
        '-U', str(db['user']),
        str(db['name']),
    ]
    with destination.open('wb') as raw:
        with gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=6) as gz:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, check=False)
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.decode('utf-8', errors='ignore')[:2000])
            gz.write(proc.stdout)


def _write_dumpdata_fallback(destination: Path) -> None:
    import io
    buf = io.StringIO()
    call_command('dumpdata', '--natural-foreign', '--natural-primary', indent=2, stdout=buf)
    with gzip.open(destination, 'wt', encoding='utf-8') as gz:
        gz.write(buf.getvalue())


def create_database_backup(created_by=None, manual: bool = False, note: str = '') -> BackupLog:
    root = backup_root()
    now = timezone.localtime()
    folder = root / ('manual' if manual else 'daily')
    filename = f"db_{now.strftime('%Y%m%d_%H%M%S')}.sql.gz"
    destination = folder / filename
    log = BackupLog.objects.create(
        backup_type='database_manual' if manual else 'database_daily',
        status='running',
        started_at=timezone.now(),
        file_path=str(destination),
        file_name=filename,
        is_manual=manual,
        note=note,
    )
    try:
        try:
            _write_pg_dump(destination)
        except Exception as pg_error:
            fallback = destination.with_suffix(destination.suffix + '.json.gz')
            destination = fallback
            filename = fallback.name
            _write_dumpdata_fallback(destination)
            log.note = (log.note + f' | pg_dump fallback: {pg_error}').strip(' |')
        log.file_path = str(destination)
        log.file_name = filename
        log.file_size = destination.stat().st_size
        log.checksum_sha256 = sha256_file(destination)
        log.status = 'success'
        log.finished_at = timezone.now()
        log.disk_free_bytes = disk_info().free
        log.save(update_fields=['file_path','file_name','file_size','checksum_sha256','status','finished_at','disk_free_bytes','note','updated_at'])
    except Exception as exc:
        log.status = 'failed'
        log.error_message = str(exc)[:4000]
        log.finished_at = timezone.now()
        log.save(update_fields=['status','error_message','finished_at','updated_at'])
        raise
    return log


def _safe_tar_members(project_root: Path) -> Iterable[Path]:
    excluded_names = {'venv', '.venv', '__pycache__', '.git', 'node_modules', '.pytest_cache'}
    excluded_files = {'.env', 'db.sqlite3'}
    secret_suffixes = ('.key', '.pem', '.crt')
    excluded_roots = {
        (project_root / 'backups').resolve(),
        (project_root / 'logs').resolve(),
        (project_root / 'staticfiles').resolve(),
    }
    for path in project_root.rglob('*'):
        try:
            resolved = path.resolve()
        except FileNotFoundError:
            continue
        if any(part in excluded_names for part in path.parts):
            continue
        if any(resolved == root or root in resolved.parents for root in excluded_roots):
            continue
        if path.name in excluded_files or path.name.endswith(secret_suffixes):
            continue
        if path.is_file():
            yield path


def create_full_backup(created_by=None, note: str = '') -> BackupLog:
    root = backup_root()
    project_root = Path(settings.PROJECT_ROOT).resolve()
    now = timezone.localtime()
    folder = root / 'manual'
    filename = f"full_{now.strftime('%Y%m%d_%H%M%S')}.tar.gz"
    destination = folder / filename
    log = BackupLog.objects.create(
        backup_type='full_manual',
        status='running',
        started_at=timezone.now(),
        file_path=str(destination),
        file_name=filename,
        is_manual=True,
        note=note,
    )
    try:
        with tarfile.open(destination, 'w:gz', compresslevel=6) as tar:
            for path in _safe_tar_members(project_root):
                arcname = path.relative_to(project_root.parent)
                tar.add(path, arcname=str(arcname), recursive=False)
        log.file_size = destination.stat().st_size
        log.checksum_sha256 = sha256_file(destination)
        log.status = 'success'
        log.finished_at = timezone.now()
        log.disk_free_bytes = disk_info().free
        log.save(update_fields=['file_size','checksum_sha256','status','finished_at','disk_free_bytes','updated_at'])
    except Exception as exc:
        log.status = 'failed'
        log.error_message = str(exc)[:4000]
        log.finished_at = timezone.now()
        log.save(update_fields=['status','error_message','finished_at','updated_at'])
        raise
    return log


def cleanup_old_backups() -> dict:
    root = backup_root()
    removed = []
    cutoff = timezone.now() - timedelta(days=DAILY_RETENTION_DAYS)
    old_daily = BackupLog.objects.filter(backup_type='database_daily', created_at__lt=cutoff, status='success')
    for log in old_daily:
        p = Path(log.file_path)
        if p.exists():
            p.unlink()
            removed.append(str(p))
        log.status = 'deleted_by_retention'
        log.save(update_fields=['status','updated_at'])

    manual_full = list(BackupLog.objects.filter(backup_type='full_manual', status='success').order_by('-created_at'))
    for log in manual_full[MANUAL_FULL_KEEP:]:
        p = Path(log.file_path)
        if p.exists():
            p.unlink()
            removed.append(str(p))
        log.status = 'deleted_by_retention'
        log.save(update_fields=['status','updated_at'])
    return {'removed_count': len(removed), 'removed_files': removed}


def backup_health() -> dict:
    now = timezone.now()
    last_db = BackupLog.objects.filter(backup_type__in=['database_daily','database_manual'], status='success').order_by('-created_at').first()
    last_full = BackupLog.objects.filter(backup_type='full_manual', status='success').order_by('-created_at').first()
    info = disk_info()
    full_age_days = None
    if last_full:
        full_age_days = (now - last_full.created_at).days
    alerts = []
    if not last_db:
        alerts.append('Database backup hali olinmagan.')
    if not last_full:
        alerts.append('To‘liq backup hali olinmagan.')
    elif full_age_days is not None and full_age_days >= 14:
        alerts.append('Muhim: to‘liq backup 14 kundan beri olinmagan.')
    elif full_age_days is not None and full_age_days >= 7:
        alerts.append('Eslatma: to‘liq backup 7 kundan beri olinmagan.')
    if info.warning:
        alerts.append(f'Disk joyi kamaygan: bo‘sh joy {info.free_percent}%.')
    failed = BackupLog.objects.filter(status='failed').order_by('-created_at').first()
    if failed:
        alerts.append(f'Oxirgi backup xatosi: {failed.error_message[:160]}')
    return {
        'disk': info,
        'last_db': last_db,
        'last_full': last_full,
        'full_age_days': full_age_days,
        'alerts': alerts,
    }
