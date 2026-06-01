from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import BackupLog
from .services import (
    backup_health,
    cleanup_old_backups,
    create_database_backup,
    create_full_backup,
    human_bytes,
)


def _backup_admin_required(user):
    if not (user.is_superuser or user.is_staff):
        raise PermissionDenied('Backup bo‘limi faqat admin/mas’ul web foydalanuvchi uchun.')


@login_required
@permission_required('view_backups')
def backup_home(request):
    _backup_admin_required(request.user)
    logs = BackupLog.objects.order_by('-created_at')[:50]
    health = backup_health()
    return render(request, 'backups/home.html', {
        'logs': logs,
        'health': health,
        'human_bytes': human_bytes,
    })


@login_required
@require_POST
@permission_required('manage_backups')
def manual_database_backup(request):
    _backup_admin_required(request.user)
    try:
        log = create_database_backup(created_by=request.user, manual=True, note='Web panel orqali qo‘lda olindi')
        messages.success(request, f'Database backup tayyor: {log.file_name}')
    except Exception as exc:
        messages.error(request, f'Database backup xatosi: {exc}')
    return redirect('backup_home')


@login_required
@require_POST
@permission_required('manage_backups')
def manual_full_backup(request):
    _backup_admin_required(request.user)
    try:
        log = create_full_backup(created_by=request.user, note='Web panel orqali haftalik to‘liq backup')
        messages.success(request, f'To‘liq backup tayyor: {log.file_name}')
    except Exception as exc:
        messages.error(request, f'To‘liq backup xatosi: {exc}')
    return redirect('backup_home')


@login_required
@require_POST
@permission_required('manage_backups')
def cleanup_backups(request):
    _backup_admin_required(request.user)
    result = cleanup_old_backups()
    messages.success(request, f"Retention tozalash tugadi. O‘chirilgan fayllar: {result['removed_count']} ta")
    return redirect('backup_home')


@login_required
@permission_required('manage_backups')
def download_backup(request, pk):
    _backup_admin_required(request.user)
    log = get_object_or_404(BackupLog, pk=pk, status='success')
    path = Path(log.file_path)
    if not path.exists() or not path.is_file():
        raise Http404('Backup fayli diskda topilmadi')
    log.mark_downloaded()
    return FileResponse(path.open('rb'), as_attachment=True, filename=log.file_name or path.name)


@login_required
@require_POST
@permission_required('manage_backups')
def delete_backup_file(request, pk):
    _backup_admin_required(request.user)
    log = get_object_or_404(BackupLog, pk=pk)
    path = Path(log.file_path)
    if path.exists() and path.is_file():
        path.unlink()
    log.status = 'deleted_manual'
    log.save(update_fields=['status','updated_at'])
    messages.success(request, 'Backup fayli o‘chirildi, log tarixi saqlandi.')
    return redirect('backup_home')
