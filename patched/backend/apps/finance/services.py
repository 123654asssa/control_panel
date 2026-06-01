from __future__ import annotations
import secrets
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from apps.audit.models import AuditLog
from apps.documents.services import has_required_attachment
from .models import MoneyTransaction

def next_number(prefix: str, model) -> str:
    stamp = timezone.now().strftime('%Y%m%d%H%M%S')
    suffix = secrets.token_hex(2).upper()
    return f'{prefix}-{stamp}-{suffix}'

def is_high_value(amount, currency):
    total = Decimal(str(amount or 0))
    if currency == 'USD':
        return total >= Decimal(str(getattr(settings, 'HIGH_VALUE_USD_LIMIT', 25000)))
    return total >= Decimal(str(getattr(settings, 'HIGH_VALUE_UZS_LIMIT', 250000000)))

def prepare_money_transaction(obj: MoneyTransaction):
    if not obj.transaction_number:
        prefix = 'PK' if obj.type in ['money_in','debt_payment_received','sale_payment','refund'] else 'PCH'
        obj.transaction_number = next_number(prefix, MoneyTransaction)
    obj.is_high_value = is_high_value(obj.amount, obj.currency)
    return obj

def _require_high_value_docs(obj: MoneyTransaction):
    if obj.is_high_value and not has_required_attachment('money_transaction', obj.id):
        raise ValueError('Katta summa pul operatsiyasida chek/rasm/hujjat majburiy. Avval hujjat biriktiring.')

@transaction.atomic
def approve_money_transaction(obj: MoneyTransaction, user):
    obj = MoneyTransaction.objects.select_for_update().get(pk=obj.pk)
    if obj.status != 'pending':
        raise ValueError('Faqat pending holatdagi pul operatsiyasi tasdiqlanadi.')
    _require_high_value_docs(obj)
    obj.status = 'approved'
    obj.approved_by = user
    obj.approved_at = timezone.now()
    if not obj.transaction_number:
        prepare_money_transaction(obj)
    obj.save(update_fields=['status','approved_by','approved_at','transaction_number','is_high_value','updated_at'])
    AuditLog.objects.create(user_id_snapshot=getattr(user,'id',None), action='money_transaction_approved', entity_type='money_transaction', entity_id=str(obj.id), source='web', new_values={'number': obj.transaction_number, 'amount': str(obj.amount), 'currency': obj.currency, 'high_value': obj.is_high_value})
    return obj

@transaction.atomic
def reject_money_transaction(obj: MoneyTransaction, user, reason=''):
    obj = MoneyTransaction.objects.select_for_update().get(pk=obj.pk)
    if obj.status != 'pending':
        raise ValueError('Faqat pending operatsiya rad etiladi.')
    obj.status = 'rejected'
    obj.rejected_reason = reason or 'Rad etildi'
    obj.save(update_fields=['status','rejected_reason','updated_at'])
    AuditLog.objects.create(user_id_snapshot=getattr(user,'id',None), action='money_transaction_rejected', entity_type='money_transaction', entity_id=str(obj.id), source='web', new_values={'reason': obj.rejected_reason})
    return obj
