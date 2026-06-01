from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Permission, Role, RolePermission
from apps.employees.constants import BUTTONS, ROLE_BUTTONS
from apps.employees.models import BotButtonPermission
from apps.settings_panel.models import HighValueRule, SystemSetting
from django.conf import settings

ROLES = [
    ('super_admin', 'Super Admin', 'Супер админ'),
    ('boss', 'Boshliq', 'Руководитель'),
    ('accountant', 'Hisobchi / mas’ul xodim', 'Бухгалтер / ответственный'),
    ('storekeeper', 'Omborchi', 'Кладовщик'),
    ('production_manager', 'Ishlab chiqarish mas’uli', 'Ответственный производства'),
    ('scale_operator', 'Tarozibon', 'Весовщик'),
    ('technologist', 'Texnolog / sifat nazoratchisi', 'Технолог / контроль качества'),
    ('sales_manager', 'Savdo mas’uli', 'Ответственный продаж'),
]

PERMISSIONS = [
    ('view_dashboard', 'Dashboard ko‘rish', 'Просмотр dashboard', 'dashboard'),
    ('view_reports', 'Hisobotlarni ko‘rish', 'Просмотр отчётов', 'reports'),
    ('export_reports', 'Hisobotlarni export qilish', 'Экспорт отчётов', 'reports'),
    ('approve_operations', 'Operatsiyalarni tasdiqlash/rad etish', 'Подтверждение/отклонение операций', 'approvals'),
    ('manage_employees', 'Xodimlarni boshqarish', 'Управление сотрудниками', 'employees'),
    ('manage_bot_access', 'Telegram ID va bot buttonlarni boshqarish', 'Управление Telegram ID и кнопками', 'telegram'),
    ('view_audit_logs', 'Audit log ko‘rish', 'Просмотр audit log', 'audit'),
    ('manage_catalog', 'Mahsulot va birlik katalogini boshqarish', 'Управление каталогом', 'catalog'),
    ('manage_warehouses', 'Omborlarni boshqarish', 'Управление складами', 'warehouses'),
    ('view_warehouse_balances', 'Ombor qoldiqlarini ko‘rish', 'Просмотр остатков склада', 'warehouses'),
    ('manage_stock', 'Kirim/chiqim yaratish va ko‘rish', 'Управление приходом/расходом', 'stock'),
    ('manage_sales', 'Savdo va nasiya operatsiyalari', 'Операции продаж', 'sales'),
    ('manage_finance', 'Pul operatsiyalari', 'Финансовые операции', 'finance'),
    ('manage_debts', 'Qarzlarni boshqarish', 'Управление долгами', 'debts'),
    ('manage_partners', 'Hamkorlarni boshqarish', 'Управление партнёрами', 'partners'),
    ('manage_documents', 'Hujjatlarni yuklash/yuklab olish/o‘chirish', 'Управление документами', 'documents'),
    ('manage_corrections', 'Tuzatish so‘rovlarini boshqarish', 'Управление исправлениями', 'corrections'),
    ('view_backups', 'Backup holatini ko‘rish', 'Просмотр backup', 'backups'),
    ('manage_backups', 'Backup yaratish/o‘chirish/yuklab olish', 'Управление backup', 'backups'),
    ('manage_security', 'Xavfsizlik markazini boshqarish', 'Управление безопасностью', 'security'),
    ('view_monitoring', 'Monitoringni ko‘rish', 'Просмотр мониторинга', 'monitoring'),
    ('manage_monitoring', 'Monitoring xatolarini boshqarish', 'Управление мониторингом', 'monitoring'),
    ('manage_data_quality', 'Data Quality boshqaruvi', 'Управление качеством данных', 'data_quality'),
    ('manage_settings', 'Tizim sozlamalarini boshqarish', 'Управление настройками', 'settings'),
]

ROLE_PERMISSION_MAP = {
    'super_admin': [p[0] for p in PERMISSIONS],
    'boss': [
        'view_dashboard', 'view_reports', 'export_reports', 'approve_operations',
        'view_warehouse_balances', 'manage_sales', 'manage_finance', 'manage_debts',
        'manage_partners', 'manage_documents', 'manage_corrections', 'view_audit_logs',
        'view_backups', 'manage_security', 'view_monitoring', 'manage_monitoring',
        'manage_data_quality', 'manage_settings',
    ],
    'accountant': [
        'view_dashboard', 'view_reports', 'export_reports', 'approve_operations',
        'manage_finance', 'manage_debts', 'manage_documents', 'manage_partners',
        'manage_corrections', 'view_warehouse_balances',
    ],
    'storekeeper': [
        'view_dashboard', 'manage_stock', 'view_warehouse_balances', 'manage_documents',
        'manage_partners', 'manage_corrections',
    ],
    'production_manager': [
        'view_dashboard', 'manage_stock', 'view_warehouse_balances', 'manage_documents',
        'manage_sales', 'manage_corrections',
    ],
    'scale_operator': ['view_dashboard', 'manage_stock', 'view_warehouse_balances', 'manage_documents', 'manage_corrections'],
    'technologist': ['view_dashboard', 'view_warehouse_balances', 'manage_documents', 'manage_corrections', 'manage_data_quality'],
    'sales_manager': [
        'view_dashboard', 'manage_sales', 'manage_debts', 'manage_finance',
        'manage_documents', 'manage_partners', 'manage_corrections',
    ],
}

class Command(BaseCommand):
    help = 'Seed Phase 2 roles, permissions, bot button permissions and high value defaults.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Only show what would be created')

    @transaction.atomic
    def handle(self, *args, **options):
        dry = options['dry_run']
        if dry:
            self.stdout.write(self.style.WARNING('DRY RUN: database o‘zgarmaydi.'))

        role_objects = {}
        for code, uz, ru in ROLES:
            if dry:
                self.stdout.write(f'ROLE {code}: {uz}')
                continue
            role, _ = Role.objects.update_or_create(code=code, defaults={'name_uz': uz, 'name_ru': ru, 'is_system': True})
            role_objects[code] = role

        perm_objects = {}
        for code, uz, ru, module in PERMISSIONS:
            if dry:
                self.stdout.write(f'PERMISSION {code}: {uz}')
                continue
            perm, _ = Permission.objects.update_or_create(code=code, defaults={'name_uz': uz, 'name_ru': ru, 'module': module})
            perm_objects[code] = perm

        if not dry:
            for role_code, perm_codes in ROLE_PERMISSION_MAP.items():
                role = role_objects.get(role_code)
                if not role:
                    continue
                for perm_code in perm_codes:
                    RolePermission.objects.get_or_create(role=role, permission=perm_objects[perm_code])

            for role_code, button_codes in ROLE_BUTTONS.items():
                role = role_objects.get(role_code)
                if not role:
                    continue
                for index, button_code in enumerate(button_codes, start=1):
                    title_uz, title_ru = BUTTONS[button_code]
                    BotButtonPermission.objects.update_or_create(
                        role=role,
                        code=button_code,
                        defaults={
                            'title_uz': title_uz,
                            'title_ru': title_ru,
                            'is_active': True,
                            'sort_order': index * 10,
                        },
                    )

            HighValueRule.objects.get_or_create(
                id=1,
                defaults={
                    'usd_limit': settings.HIGH_VALUE_USD_LIMIT,
                    'uzs_limit': settings.HIGH_VALUE_UZS_LIMIT,
                    'require_file': True,
                    'require_comment': True,
                    'is_active': True,
                },
            )
            SystemSetting.objects.update_or_create(
                key='phase2_status',
                defaults={'value': {'installed': True, 'module': 'telegram_role_buttons'}, 'description': 'Phase 2 installed marker'},
            )

        self.stdout.write(self.style.SUCCESS('Phase 2 seed tayyor.'))
