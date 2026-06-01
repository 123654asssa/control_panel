from __future__ import annotations
from decimal import Decimal
from importlib import import_module
from django.apps import apps
from django.db import transaction
from django.utils import timezone
from apps.audit.models import AuditLog
from .models import Approval

ENTITY_CONFIG = {
    'stock_entry': {
        'model': 'stock.StockEntry', 'approve': 'apps.stock.services.approve_entry',
        'number': 'entry_number', 'employee': 'employee', 'amount': 'total_amount', 'currency': 'currency', 'high': 'is_high_value',
        'title': lambda o: f'{getattr(o, "entry_number", "") or "Kirim"} · {o.product} · {o.quantity} {o.unit}',
    },
    'stock_output': {
        'model': 'stock.StockOutput', 'approve': 'apps.stock.services.approve_output',
        'number': 'output_number', 'employee': 'employee', 'high': None,
        'title': lambda o: f'{getattr(o, "output_number", "") or "Chiqim"} · {o.product} · {o.quantity} {o.unit}',
    },
    'sale': {
        'model': 'sales.Sale', 'approve': 'apps.sales.services.approve_sale', 'reject': 'apps.sales.services.reject_sale',
        'number': 'sale_number', 'employee': 'employee', 'amount': 'total_amount', 'currency': 'currency', 'high': 'is_high_value',
        'title': lambda o: f'{getattr(o, "sale_number", "") or "Savdo"} · {o.product} · {o.total_amount} {o.currency}',
    },
    'money_transaction': {
        'model': 'finance.MoneyTransaction', 'approve': 'apps.finance.services.approve_money_transaction', 'reject': 'apps.finance.services.reject_money_transaction',
        'number': 'transaction_number', 'employee': 'employee', 'amount': 'amount', 'currency': 'currency', 'high': 'is_high_value',
        'title': lambda o: f'{getattr(o, "transaction_number", "") or "Pul"} · {o.amount} {o.currency} · {o.get_type_display()}',
    },
    'debt_payment': {
        'model': 'debts.DebtPayment', 'approve': 'apps.debts.services.approve_debt_payment',
        'number': None, 'employee': 'employee', 'amount': 'amount', 'currency': 'currency', 'high': 'is_high_value',
        'title': lambda o: f'Qarz to‘lovi · {o.debt} · {o.amount} {o.currency}',
    },
    'correction_request': {
        'model': 'corrections.CorrectionRequest', 'approve': 'apps.corrections.services.approve_correction', 'reject': 'apps.corrections.services.reject_correction',
        'number': 'request_number', 'employee': 'requested_by_employee', 'high': None,
        'title': lambda o: f'{getattr(o, "request_number", "") or "Tuzatish"} · {o.target_entity_type} #{o.target_entity_id}',
    },
}

def _load_callable(path):
    mod, name = path.rsplit('.', 1)
    return getattr(import_module(mod), name)

def get_model_for(entity_type):
    cfg = ENTITY_CONFIG.get(entity_type)
    if not cfg:
        raise ValueError(f'Unknown approval entity_type: {entity_type}')
    app_label, model_name = cfg['model'].split('.')
    return apps.get_model(app_label, model_name)

def get_target(entity_type, entity_id):
    return get_model_for(entity_type).objects.get(pk=entity_id)

def snapshot(obj):
    data = {}
    for field in obj._meta.fields:
        name = field.name
        val = getattr(obj, name, None)
        if hasattr(val, 'pk'):
            val = val.pk
        elif hasattr(val, 'isoformat'):
            val = val.isoformat()
        else:
            val = str(val) if isinstance(val, Decimal) else val
        data[name] = val
    return data

def build_summary(entity_type, obj):
    cfg = ENTITY_CONFIG[entity_type]
    data = {
        'status': getattr(obj, 'status', ''),
        'number': getattr(obj, cfg.get('number') or '', '') if cfg.get('number') else '',
    }
    for name in ['product','warehouse','source_warehouse','customer','partner','debt','employee']:
        if hasattr(obj, name):
            val = getattr(obj, name)
            data[name] = str(val) if val else ''
    for name in ['quantity','unit','total_amount','amount','currency','paid_amount','debt_amount','payment_type','sale_type','type','comment']:
        if hasattr(obj, name):
            val = getattr(obj, name)
            if hasattr(val, 'pk'):
                data[name] = str(val)
            elif isinstance(val, Decimal):
                data[name] = str(val)
            elif hasattr(val, 'isoformat'):
                data[name] = val.isoformat()
            else:
                data[name] = val
    return data

def sync_approval(entity_type, obj):
    cfg = ENTITY_CONFIG.get(entity_type)
    if not cfg:
        return None
    status = getattr(obj, 'status', None)
    existing = Approval.objects.filter(entity_type=entity_type, entity_id=obj.pk).first()
    if status != 'pending':
        if existing and existing.status == 'pending' and status in ['approved','rejected','cancelled']:
            existing.status = status if status in ['approved','rejected','cancelled'] else existing.status
            existing.save(update_fields=['status','updated_at'])
        return existing
    title = cfg['title'](obj) if callable(cfg.get('title')) else str(obj)
    employee = getattr(obj, cfg.get('employee') or '', None) if cfg.get('employee') else None
    amount = getattr(obj, cfg.get('amount') or '', None) if cfg.get('amount') else None
    currency = getattr(obj, cfg.get('currency') or '', '') if cfg.get('currency') else ''
    is_high = bool(getattr(obj, cfg.get('high') or '', False)) if cfg.get('high') else False
    priority = 'high_value' if is_high else 'normal'
    row, _ = Approval.objects.update_or_create(
        entity_type=entity_type, entity_id=obj.pk,
        defaults={
            'title': title[:255], 'summary': build_summary(entity_type, obj),
            'requested_by_employee': employee, 'amount': amount, 'currency': currency or '',
            'is_high_value': is_high, 'priority': priority, 'status': 'pending',
        }
    )
    return row

@transaction.atomic
def approve_approval(approval: Approval, user, comment=''):
    approval = Approval.objects.select_for_update().get(pk=approval.pk)
    if approval.status != 'pending':
        raise ValueError('Faqat pending approval tasdiqlanadi.')
    cfg = ENTITY_CONFIG[approval.entity_type]
    obj = get_target(approval.entity_type, approval.entity_id)
    approve_path = cfg.get('approve')
    if not approve_path:
        raise ValueError('Bu entity uchun approve service ulanmagan.')
    result = _load_callable(approve_path)(obj, user)
    approval.mark_decided('approved', user, comment)
    AuditLog.objects.create(user_id_snapshot=getattr(user, 'id', None), action='approval_approved', entity_type='approval', entity_id=str(approval.id), source='web', new_values={'approval_number': approval.approval_number, 'target': f'{approval.entity_type}:{approval.entity_id}', 'comment': comment})
    return result

@transaction.atomic
def reject_approval(approval: Approval, user, reason=''):
    approval = Approval.objects.select_for_update().get(pk=approval.pk)
    if approval.status != 'pending':
        raise ValueError('Faqat pending approval rad etiladi.')
    cfg = ENTITY_CONFIG[approval.entity_type]
    obj = get_target(approval.entity_type, approval.entity_id)
    reject_path = cfg.get('reject')
    if reject_path:
        _load_callable(reject_path)(obj, user, reason=reason)
    else:
        # Fallback: domain service bo‘lmasa ham status xavfsiz rad etiladi.
        if getattr(obj, 'status', None) != 'pending':
            raise ValueError('Faqat pending target rad etiladi.')
        obj.status = 'rejected'
        if hasattr(obj, 'rejected_reason'):
            obj.rejected_reason = reason or 'Rad etildi'
            obj.save(update_fields=['status','rejected_reason','updated_at'])
        else:
            obj.save(update_fields=['status','updated_at'])
        AuditLog.objects.create(user_id_snapshot=getattr(user, 'id', None), action=f'{approval.entity_type}_rejected', entity_type=approval.entity_type, entity_id=str(obj.pk), source='web', new_values={'reason': reason})
    approval.mark_decided('rejected', user, reason)
    AuditLog.objects.create(user_id_snapshot=getattr(user, 'id', None), action='approval_rejected', entity_type='approval', entity_id=str(approval.id), source='web', new_values={'approval_number': approval.approval_number, 'target': f'{approval.entity_type}:{approval.entity_id}', 'reason': reason})
    return obj
