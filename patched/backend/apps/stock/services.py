import secrets
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from apps.audit.models import AuditLog
from apps.catalog.models import UnitConversion
from apps.warehouses.services import get_balance
from apps.documents.services import has_required_attachment
from apps.partners.models import Partner
from apps.partners.services import normalize_partner_name
from apps.finance.models import MoneyTransaction
from apps.finance.services import prepare_money_transaction
from apps.debts.services import create_debt
from .models import StockEntry, StockOutput, StockLedger

def convert_quantity(quantity, from_unit, to_unit):
    quantity = Decimal(str(quantity))
    if from_unit_id(from_unit) == from_unit_id(to_unit):
        return quantity
    conv = UnitConversion.objects.filter(from_unit=from_unit, to_unit=to_unit).first()
    if not conv:
        raise ValueError(f'Birlik konvertatsiyasi topilmadi: {from_unit} → {to_unit}')
    return (quantity * conv.multiplier).quantize(Decimal('0.001'))

def from_unit_id(unit):
    return getattr(unit, 'id', unit)

def is_high_value(total_amount, currency):
    total = Decimal(str(total_amount or 0))
    if currency == 'USD':
        return total >= Decimal(str(getattr(settings, 'HIGH_VALUE_USD_LIMIT', 25000)))
    return total >= Decimal(str(getattr(settings, 'HIGH_VALUE_UZS_LIMIT', 250000000)))

def prepare_entry(entry: StockEntry):
    if not entry.entry_number:
        entry.entry_number = next_number('KR', StockEntry)
    entry.base_unit = entry.product.default_unit
    entry.base_quantity = convert_quantity(entry.quantity, entry.unit, entry.base_unit)
    entry.total_amount = (Decimal(str(entry.quantity)) * Decimal(str(entry.price_per_unit or 0))).quantize(Decimal('0.01'))
    entry.debt_amount = max(Decimal('0'), Decimal(str(entry.total_amount)) - Decimal(str(entry.paid_amount or 0)))
    entry.is_high_value = is_high_value(entry.total_amount, entry.currency)
    return entry

def prepare_output(output: StockOutput):
    if not output.output_number:
        output.output_number = next_number('CH', StockOutput)
    output.base_unit = output.product.default_unit
    output.base_quantity = convert_quantity(output.quantity, output.unit, output.base_unit)
    return output

def next_number(prefix: str, model) -> str:
    stamp = timezone.now().strftime('%Y%m%d%H%M%S')
    suffix = secrets.token_hex(2).upper()
    return f'{prefix}-{stamp}-{suffix}'

def _validate_high_value_entry_documents(entry: StockEntry):
    if entry.is_high_value and not has_required_attachment('stock_entry', entry.id):
        raise ValueError('Katta summa operatsiyasida hujjat/rasm/chek/nakladnoy majburiy. Avval hujjat biriktiring.')

@transaction.atomic
def approve_entry(entry: StockEntry, user):
    entry = StockEntry.objects.select_for_update().get(pk=entry.pk)
    if entry.status != 'pending':
        raise ValueError('Faqat pending holatdagi kirim tasdiqlanadi.')
    _validate_high_value_entry_documents(entry)
    entry.status = 'approved'
    entry.approved_by = user
    entry.approved_at = timezone.now()
    if not entry.entry_number:
        entry.entry_number = next_number('KR', StockEntry)
    entry.save(update_fields=['status','approved_by','approved_at','entry_number','updated_at'])
    ledger, created = StockLedger.objects.get_or_create(
        source_type='stock_entry', source_id=entry.id, operation_type='entry', direction='in',
        defaults={
            'warehouse': entry.warehouse,
            'product': entry.product,
            'quantity': entry.quantity,
            'unit': entry.unit,
            'base_quantity': entry.base_quantity,
            'base_unit': entry.base_unit,
            'employee': entry.employee,
            'approved_by': user,
            'approved_at': timezone.now(),
            'status': 'approved',
            'note': 'Phase 5 kirim tasdiqlandi: hujjat gate tekshirildi',
        }
    )
    partner = None
    if entry.supplier_name:
        normalized = normalize_partner_name(entry.supplier_name)
        partner = Partner.objects.filter(normalized_name=normalized).first()
        if not partner:
            partner = Partner.objects.create(name=entry.supplier_name.strip(), type='supplier')
    money_tx = None
    if entry.paid_amount and entry.paid_amount > 0:
        money_tx = MoneyTransaction(
            type='purchase_payment',
            amount=entry.paid_amount,
            currency=entry.currency,
            payment_method='cash' if entry.payment_type in ['cash','partial','mixed'] else 'bank',
            partner=partner,
            employee=entry.employee,
            related_type='stock_entry',
            related_id=entry.id,
            description=f'{entry.entry_number} xomashyo xarid to‘lovi',
            comment=entry.comment,
            status='approved',
            approved_by=user,
            approved_at=timezone.now(),
        )
        prepare_money_transaction(money_tx)
        money_tx.save()
    debt = None
    if entry.debt_amount and entry.debt_amount > 0 and partner:
        debt = create_debt(
            debt_type='we_owe', partner=partner, total_amount=entry.debt_amount, currency=entry.currency,
            related_type='stock_entry', related_id=entry.id, employee=entry.employee, approved_by=user,
            comment=f'{entry.entry_number} bo‘yicha yetkazib beruvchi qarzi',
        )
    AuditLog.objects.create(user_id_snapshot=getattr(user, 'id', None), action='stock_entry_approved', entity_type='stock_entry', entity_id=str(entry.id), source='web', new_values={'entry_number': entry.entry_number, 'created_ledger': created, 'high_value': entry.is_high_value, 'money_transaction': getattr(money_tx, 'transaction_number', None), 'debt_number': getattr(debt, 'debt_number', None)})
    return entry

@transaction.atomic
def approve_output(output: StockOutput, user):
    output = StockOutput.objects.select_for_update().get(pk=output.pk)
    if output.status != 'pending':
        raise ValueError('Faqat pending holatdagi chiqim tasdiqlanadi.')
    current = get_balance(output.warehouse, output.product)
    if current < output.base_quantity:
        raise ValueError(f'Omborda yetarli qoldiq yo‘q. Hozirgi qoldiq: {current} {output.base_unit}')
    output.status = 'approved'
    output.approved_by = user
    output.approved_at = timezone.now()
    if not output.output_number:
        output.output_number = next_number('CH', StockOutput)
    output.save(update_fields=['status','approved_by','approved_at','output_number','updated_at'])
    operation = 'output'
    if output.output_type in ['sale','debt_sale','transfer','waste','return']:
        operation = output.output_type
    ledger, created = StockLedger.objects.get_or_create(
        source_type='stock_output', source_id=output.id, operation_type=operation, direction='out',
        defaults={
            'warehouse': output.warehouse,
            'product': output.product,
            'quantity': output.quantity,
            'unit': output.unit,
            'base_quantity': output.base_quantity,
            'base_unit': output.base_unit,
            'employee': output.employee,
            'approved_by': user,
            'approved_at': timezone.now(),
            'status': 'approved',
            'note': 'Phase 5 chiqim tasdiqlandi',
        }
    )
    AuditLog.objects.create(user_id_snapshot=getattr(user, 'id', None), action='stock_output_approved', entity_type='stock_output', entity_id=str(output.id), source='web', new_values={'output_number': output.output_number, 'created_ledger': created})
    return output
