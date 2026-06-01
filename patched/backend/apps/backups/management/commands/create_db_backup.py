import gzip, shutil, subprocess
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils import timezone
from apps.backups.models import BackupLog

class Command(BaseCommand):
    help = 'Create compressed PostgreSQL database backup using pg_dump.'
    def handle(self, *args, **options):
        backup_dir = Path(settings.BACKUP_DIR) / 'daily'
        backup_dir.mkdir(parents=True, exist_ok=True)
        ts = timezone.now().strftime('%Y%m%d_%H%M%S')
        raw = backup_dir / f'control_panel_db_{ts}.sql'
        gz = backup_dir / f'{raw.name}.gz'
        log = BackupLog.objects.create(backup_type='database', status='running', started_at=timezone.now())
        db = settings.DATABASES['default']
        try:
            env = {**__import__('os').environ, 'PGPASSWORD': db.get('PASSWORD','')}
            cmd = ['pg_dump','-h',db.get('HOST','127.0.0.1'),'-p',str(db.get('PORT','5432')),'-U',db.get('USER'),db.get('NAME')]
            with raw.open('wb') as f:
                subprocess.check_call(cmd, stdout=f, env=env)
            with raw.open('rb') as src, gzip.open(gz,'wb') as dst:
                shutil.copyfileobj(src,dst)
            raw.unlink(missing_ok=True)
            log.file_path=str(gz); log.file_size=gz.stat().st_size; log.status='success'; log.finished_at=timezone.now(); log.save()
            self.stdout.write(self.style.SUCCESS(f'Backup created: {gz}'))
        except Exception as e:
            log.status='failed'; log.error_message=str(e); log.finished_at=timezone.now(); log.save()
            raise
