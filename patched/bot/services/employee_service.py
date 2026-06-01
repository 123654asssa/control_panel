from asgiref.sync import sync_to_async
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.employees.models import BotButtonPermission, TelegramAccount

try:
    from apps.security.services import record_unknown_telegram_access, create_security_event
except Exception:
    record_unknown_telegram_access = None
    create_security_event = None


@sync_to_async
def get_employee_by_telegram_id(telegram_id: int, username='', first_name='', last_name=''):
    try:
        account = TelegramAccount.objects.select_related('employee', 'employee__role').get(telegram_id=telegram_id)
    except TelegramAccount.DoesNotExist:
        AuditLog.objects.create(
            telegram_id_snapshot=telegram_id,
            action='telegram_unauthorized_start',
            source='telegram_bot',
            note=f'username={username}; first_name={first_name}; last_name={last_name}',
        )
        if record_unknown_telegram_access:
            record_unknown_telegram_access(
                telegram_id=telegram_id,
                username=username or '',
                first_name=first_name or '',
                last_name=last_name or '',
            )
        return None, None, 'not_found'

    account.username = username or account.username
    account.first_name = first_name or account.first_name
    account.last_name = last_name or account.last_name
    account.last_seen_at = timezone.now()
    account.save(update_fields=['username', 'first_name', 'last_name', 'last_seen_at', 'updated_at'])

    employee = account.employee
    if not account.is_allowed or not employee.can_use_bot or employee.status != 'active':
        AuditLog.objects.create(
            employee_id_snapshot=employee.id,
            telegram_id_snapshot=telegram_id,
            action='telegram_blocked_start',
            source='telegram_bot',
            note=f'employee={employee.full_name}; allowed={account.is_allowed}; can_use_bot={employee.can_use_bot}; status={employee.status}',
        )
        if create_security_event:
            create_security_event(
                event_type='telegram_blocked_employee_attempt',
                title='Bloklangan xodim botdan foydalanmoqchi bo‘ldi',
                message=f'{employee.full_name} / Telegram ID: {telegram_id}',
                severity='warning',
                source='telegram_bot',
                employee_id=employee.id,
                telegram_id=telegram_id,
                metadata={'allowed': account.is_allowed, 'can_use_bot': employee.can_use_bot, 'status': employee.status},
            )
        return employee, account, 'blocked'

    AuditLog.objects.create(
        employee_id_snapshot=employee.id,
        telegram_id_snapshot=telegram_id,
        action='telegram_start',
        source='telegram_bot',
        note=f'employee={employee.full_name}',
    )
    return employee, account, 'ok'


@sync_to_async
def get_employee_context(telegram_id: int):
    try:
        account = TelegramAccount.objects.select_related('employee', 'employee__role').get(telegram_id=telegram_id)
    except TelegramAccount.DoesNotExist:
        if record_unknown_telegram_access:
            record_unknown_telegram_access(telegram_id=telegram_id)
        return None, None
    return account.employee, account


@sync_to_async
def get_active_buttons(role_id: int):
    if not role_id:
        return []
    return list(
        BotButtonPermission.objects.filter(role_id=role_id, is_active=True)
        .order_by('sort_order', 'id')
        .values('code', 'title_uz', 'title_ru')
    )


@sync_to_async
def audit_bot_action(employee_id, telegram_id, action, note=''):
    AuditLog.objects.create(
        employee_id_snapshot=employee_id,
        telegram_id_snapshot=telegram_id,
        action=action,
        source='telegram_bot',
        note=note,
    )
    if create_security_event and action in {'telegram_unknown_button', 'telegram_permission_denied'}:
        create_security_event(
            event_type=action,
            title='Telegram botda ruxsatsiz amal urunishi',
            message=note[:500],
            severity='warning',
            source='telegram_bot',
            employee_id=employee_id,
            telegram_id=telegram_id,
        )
