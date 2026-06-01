from django.core.management.base import BaseCommand
from django.db import transaction
from apps.accounts.models import Permission, Role, RolePermission
from apps.employees.models import BotButtonPermission
from apps.employees.constants import BUTTONS, ROLE_BUTTONS

PERMISSIONS = [
    ('view_partners','Hamkorlarni ko‘rish','Просмотр партнёров','partners'),
    ('manage_partners','Hamkorlarni boshqarish','Управление партнёрами','partners'),
    ('view_sales','Savdoni ko‘rish','Просмотр продаж','sales'),
    ('approve_sales','Savdoni tasdiqlash','Подтверждение продаж','sales'),
    ('view_finance','Pul operatsiyalarini ko‘rish','Просмотр финансов','finance'),
    ('approve_finance','Pul operatsiyalarini tasdiqlash','Подтверждение финансов','finance'),
    ('view_debts','Nasiya/qarzlarni ko‘rish','Просмотр долгов','debts'),
    ('approve_debt_payments','Qarz to‘lovlarini tasdiqlash','Подтверждение платежей по долгам','debts'),
]
ROLE_PERMISSION_MAP = {
    'super_admin': [p[0] for p in PERMISSIONS],
    'boss': ['view_partners','view_sales','approve_sales','view_finance','approve_finance','view_debts','approve_debt_payments'],
    'accountant': ['view_partners','manage_partners','view_finance','approve_finance','view_debts','approve_debt_payments'],
    'sales_manager': ['view_partners','view_sales','view_debts'],
    'storekeeper': ['view_partners','view_sales'],
    'production_manager': ['view_sales'],
}

class Command(BaseCommand):
    help = 'Seed Phase 6 finance/sales/debts permissions and role buttons.'

    @transaction.atomic
    def handle(self, *args, **options):
        perm_objects = {}
        for code, uz, ru, module in PERMISSIONS:
            perm, _ = Permission.objects.update_or_create(code=code, defaults={'name_uz': uz, 'name_ru': ru, 'module': module})
            perm_objects[code] = perm
        for role_code, perm_codes in ROLE_PERMISSION_MAP.items():
            role = Role.objects.filter(code=role_code).first()
            if not role:
                continue
            for code in perm_codes:
                RolePermission.objects.get_or_create(role=role, permission=perm_objects[code])
        for role_code, button_codes in ROLE_BUTTONS.items():
            role = Role.objects.filter(code=role_code).first()
            if not role:
                continue
            for idx, button_code in enumerate(button_codes, start=1):
                if button_code not in BUTTONS:
                    continue
                title_uz, title_ru = BUTTONS[button_code]
                BotButtonPermission.objects.update_or_create(
                    role=role, code=button_code,
                    defaults={'title_uz': title_uz, 'title_ru': title_ru, 'is_active': True, 'sort_order': idx * 10},
                )
        self.stdout.write(self.style.SUCCESS('Phase 6 seed tayyor.'))
