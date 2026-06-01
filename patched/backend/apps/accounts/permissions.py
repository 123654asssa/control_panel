"""Central role/permission helpers for the web panel.

The project has its own Role/Permission tables. This module makes those
permissions enforceable in both views and navigation/middleware.
"""
from __future__ import annotations

from functools import wraps
from typing import Callable

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


PERMISSION_LABELS = {
    'view_dashboard': ('Dashboard ko‘rish', 'Просмотр dashboard', 'dashboard'),
    'view_reports': ('Hisobotlarni ko‘rish', 'Просмотр отчётов', 'reports'),
    'export_reports': ('Hisobotlarni export qilish', 'Экспорт отчётов', 'reports'),
    'approve_operations': ('Operatsiyalarni tasdiqlash/rad etish', 'Подтверждение/отклонение операций', 'approvals'),
    'manage_employees': ('Xodimlarni boshqarish', 'Управление сотрудниками', 'employees'),
    'manage_bot_access': ('Telegram ID va bot buttonlarni boshqarish', 'Управление Telegram ID и кнопками', 'telegram'),
    'view_audit_logs': ('Audit log ko‘rish', 'Просмотр audit log', 'audit'),
    'manage_catalog': ('Mahsulot va birlik katalogini boshqarish', 'Управление каталогом', 'catalog'),
    'manage_warehouses': ('Omborlarni boshqarish', 'Управление складами', 'warehouses'),
    'view_warehouse_balances': ('Ombor qoldiqlarini ko‘rish', 'Просмотр остатков склада', 'warehouses'),
    'manage_stock': ('Kirim/chiqim yaratish va ko‘rish', 'Управление приходом/расходом', 'stock'),
    'manage_sales': ('Savdo va nasiya operatsiyalari', 'Операции продаж', 'sales'),
    'manage_finance': ('Pul operatsiyalari', 'Финансовые операции', 'finance'),
    'manage_debts': ('Qarzlarni boshqarish', 'Управление долгами', 'debts'),
    'manage_partners': ('Hamkorlarni boshqarish', 'Управление партнёрами', 'partners'),
    'manage_documents': ('Hujjatlarni yuklash/yuklab olish/o‘chirish', 'Управление документами', 'documents'),
    'manage_corrections': ('Tuzatish so‘rovlarini boshqarish', 'Управление исправлениями', 'corrections'),
    'view_backups': ('Backup holatini ko‘rish', 'Просмотр backup', 'backups'),
    'manage_backups': ('Backup yaratish/o‘chirish/yuklab olish', 'Управление backup', 'backups'),
    'manage_security': ('Xavfsizlik markazini boshqarish', 'Управление безопасностью', 'security'),
    'view_monitoring': ('Monitoringni ko‘rish', 'Просмотр мониторинга', 'monitoring'),
    'manage_monitoring': ('Monitoring xatolarini boshqarish', 'Управление мониторингом', 'monitoring'),
    'manage_data_quality': ('Data Quality boshqaruvi', 'Управление качеством данных', 'data_quality'),
    'manage_settings': ('Tizim sozlamalarini boshqarish', 'Управление настройками', 'settings'),
}

# URL prefix -> permission required to open that module.
PATH_PERMISSION_MAP = {
    '/': 'view_dashboard',
    '/reports/': 'view_reports',
    '/approvals/': 'approve_operations',
    '/corrections/': 'manage_corrections',
    '/stock/': 'manage_stock',
    '/warehouses/balances/': 'view_warehouse_balances',
    '/warehouses/': 'manage_warehouses',
    '/sales/': 'manage_sales',
    '/finance/': 'manage_finance',
    '/debts/': 'manage_debts',
    '/partners/': 'manage_partners',
    '/catalog/': 'manage_catalog',
    '/documents/': 'manage_documents',
    '/employees/bot-buttons/': 'manage_bot_access',
    '/employees/': 'manage_employees',
    '/audit/': 'view_audit_logs',
    '/backups/': 'view_backups',
    '/security/': 'manage_security',
    '/monitoring/': 'view_monitoring',
    '/data-quality/': 'manage_data_quality',
    '/settings/': 'manage_settings',
}

# Action-level restrictions: write/destructive URLs require stricter permissions.
ACTION_PATH_PERMISSION_MAP = {
    '/reports/export/create/': 'export_reports',
    '/backups/database/manual/': 'manage_backups',
    '/backups/full/manual/': 'manage_backups',
    '/backups/cleanup/': 'manage_backups',
}

NAV_SECTIONS = [
    ('Asosiy', [
        ('Dashboard', '/', 'view_dashboard'),
        ('Tasdiqlashlar', '/approvals/', 'approve_operations'),
        ('Hisobotlar', '/reports/', 'view_reports'),
        ('Export joblar', '/reports/export/', 'export_reports'),
    ]),
    ('Ombor va savdo', [
        ('Xomashyo kirim', '/stock/entries/', 'manage_stock'),
        ('Xomashyo chiqim', '/stock/outputs/', 'manage_stock'),
        ('Ombor ledger', '/stock/ledger/', 'manage_stock'),
        ('Omborlar', '/warehouses/', 'manage_warehouses'),
        ('Ombor qoldig‘i', '/warehouses/balances/', 'view_warehouse_balances'),
        ('Savdo / Nasiya', '/sales/', 'manage_sales'),
        ('Nasiya / qarzdorlik', '/debts/', 'manage_debts'),
        ('Muddati o‘tgan qarzlar', '/debts/overdue/', 'manage_debts'),
    ]),
    ('Moliya va hujjatlar', [
        ('Pul operatsiyalari', '/finance/', 'manage_finance'),
        ('Hamkorlar', '/partners/', 'manage_partners'),
        ('Mahsulot katalogi', '/catalog/products/', 'manage_catalog'),
        ('Birliklar', '/catalog/units/', 'manage_catalog'),
        ('Hujjatlar', '/documents/', 'manage_documents'),
        ('Tuzatishlar', '/corrections/', 'manage_corrections'),
    ]),
    ('Boshqaruv', [
        ('Xodimlar', '/employees/', 'manage_employees'),
        ('Bot buttonlari', '/employees/bot-buttons/', 'manage_bot_access'),
        ('Audit log', '/audit/', 'view_audit_logs'),
        ('Backup', '/backups/', 'view_backups'),
        ('Xavfsizlik', '/security/', 'manage_security'),
        ('Monitoring', '/monitoring/', 'view_monitoring'),
        ('Xatoliklar', '/monitoring/errors/', 'manage_monitoring'),
        ('Data Quality', '/data-quality/', 'manage_data_quality'),
        ('Sozlamalar', '/settings/', 'manage_settings'),
    ]),
]


def user_has_permission(user, code: str | None) -> bool:
    if not code:
        return True
    if not getattr(user, 'is_authenticated', False):
        return False
    if getattr(user, 'is_superuser', False):
        return True
    profile = getattr(user, 'profile', None)
    role = getattr(profile, 'role', None)
    if not role:
        return False
    return role.role_permissions.filter(permission__code=code).exists()


def user_permissions(user) -> set[str]:
    if not getattr(user, 'is_authenticated', False):
        return set()
    if getattr(user, 'is_superuser', False):
        return set(PERMISSION_LABELS)
    profile = getattr(user, 'profile', None)
    role = getattr(profile, 'role', None)
    if not role:
        return set()
    return set(role.role_permissions.values_list('permission__code', flat=True))


def permission_required(code: str, *, redirect_to: str | None = None):
    def decorator(view_func: Callable):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if user_has_permission(request.user, code):
                return view_func(request, *args, **kwargs)
            if redirect_to:
                messages.error(request, 'Bu amal uchun sizda ruxsat yo‘q.')
                return redirect(redirect_to)
            raise PermissionDenied('Bu amal uchun sizda ruxsat yo‘q.')
        return wrapped
    return decorator
