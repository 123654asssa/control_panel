from __future__ import annotations
import secrets
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.audit.models import AuditLog
from apps.debts.services import create_debt
from apps.documents.services import has_required_attachment
from apps.finance.models import MoneyTransaction
from apps.finance.services import is_high_value, prepare_money_transaction
from apps.stock.models import StockLedger
from apps.stock.services import convert_quantity
from apps.warehouses.services import get_balance
from .models import Sale

def next_number(prefix: str, model) -> str:
    stamp = timezone.now().strftime('%Y%m%d%H%M%S')
    suffix = secrets.token_hex(2).upper()
    return f'{prefix}-{stamp}-{suffix}'

def prepare_sale(obj: Sale):
    if not obj.sale_number:
        obj.sale_number = next_number('SV', Sale)
    obj.base_unit = obj.product.default_unit
    obj.base_quantity = convert_quantity(obj.quantity, obj.unit, obj.base_unit)
    obj.total_amount = (Decimal(str(obj.quantity)) * Decimal(str(obj.price_per_unit or 0))).quantize(Decimal('0.01'))
    obj.debt_amount = max(Decimal('0'), Decimal(str(obj.total_amount)) - Decimal(str(obj.paid_amount or 0)))
    obj.is_high_value = is_high_value(obj.total_amount, obj.currency)
    if obj.debt_amount > 0 and obj.payment_type == 'cash':
        obj.payment_type = 'partial' if obj.paid_amount and obj.paid_amount > 0 else 'debt'
    if obj.payment_type == 'debt':
        obj.sale_type = 'debt_sale'
    elif obj.payment_type == 'partial':
        obj.sale_type = 'partial_sale'
    return obj

def _require_high_value_docs(sale: Sale):
    if sale.is_high_value and not has_required_attachment('sale', sale.id):
        raise ValueError('Katta summa savdoda hujjat/rasm/chek/nakladnoy majburiy. Avval hujjat biriktiring.')

@transaction.atomic
def approve_sale(sale: Sale, user):
    sale = Sale.objects.select_for_update().select_related('product','source_warehouse','customer','employee','unit','base_unit').get(pk=sale.pk)
    if sale.status != 'pending':
        raise ValueError('Faqat pending savdo tasdiqlanadi.')
    _require_high_value_docs(sale)
    current = get_balance(sale.source_warehouse, sale.product)
    if current < sale.base_quantity:
        raise ValueError(f'Omborda yetarli qoldiq yo‘q. Hozirgi qoldiq: {current} {sale.base_unit}')

    sale.status = 'approved'
    sale.approved_by = user
    sale.approved_at = timezone.now()
    if not sale.sale_number:
        prepare_sale(sale)
    sale.save(update_fields=['status','approved_by','approved_at','sale_number','is_high_value','updated_at'])

    StockLedger.objects.get_or_create(
        source_type='sale', source_id=sale.id, operation_type='debt_sale' if sale.debt_amount > 0 else 'sale', direction='out',
        defaults={
            'warehouse': sale.source_warehouse, 'product': sale.product, 'quantity': sale.quantity, 'unit': sale.unit,
            'base_quantity': sale.base_quantity, 'base_unit': sale.base_unit, 'employee': sale.employee,
            'approved_by': user, 'approved_at': timezone.now(), 'status': 'approved', 'note': f'{sale.sale_number} savdo tasdiqlandi',
        }
    )

    money_tx = None
    if sale.paid_amount and sale.paid_amount > 0:
        money_tx = MoneyTransaction(
            type='sale_payment', amount=sale.paid_amount, currency=sale.currency, payment_method=sale.payment_method,
            partner=sale.customer, employee=sale.employee, related_type='sale', related_id=sale.id,
            description=f'{sale.sale_number} savdo puli', comment=sale.comment, status='approved', approved_by=user, approved_at=timezone.now(),
        )
        prepare_money_transaction(money_tx)
        money_tx.save()

    debt = None
    if sale.debt_amount and sale.debt_amount > 0:
        debt = create_debt(
            debt_type='they_owe', partner=sale.customer, total_amount=sale.debt_amount, currency=sale.currency,
            due_date=sale.due_date, related_type='sale', related_id=sale.id, employee=sale.employee,
            approved_by=user, comment=f'{sale.sale_number} bo‘yicha mijoz qarzi',
        )

    AuditLog.objects.create(user_id_snapshot=getattr(user,'id',None), employee_id_snapshot=getattr(sale.employee,'id',None), action='sale_approved', entity_type='sale', entity_id=str(sale.id), source='web', new_values={'sale_number': sale.sale_number, 'paid': str(sale.paid_amount), 'debt': str(sale.debt_amount), 'money_transaction': getattr(money_tx,'transaction_number',None), 'debt_number': getattr(debt,'debt_number',None), 'high_value': sale.is_high_value})
    return sale

@transaction.atomic
def reject_sale(sale: Sale, user, reason=''):
    sale = Sale.objects.select_for_update().get(pk=sale.pk)
    if sale.status != 'pending':
        raise ValueError('Faqat pending savdo rad etiladi.')
    sale.status = 'rejected'
    sale.rejected_reason = reason or 'Rad etildi'
    sale.save(update_fields=['status','rejected_reason','updated_at'])
    AuditLog.objects.create(user_id_snapshot=getattr(user,'id',None), action='sale_rejected', entity_type='sale', entity_id=str(sale.id), source='web', new_values={'reason': sale.rejected_reason})
    return sale
