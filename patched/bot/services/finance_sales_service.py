from __future__ import annotations
from decimal import Decimal
from datetime import datetime
from asgiref.sync import sync_to_async

from apps.catalog.models import Product, Unit
from apps.partners.models import Partner
from apps.warehouses.models import Warehouse
from apps.finance.models import MoneyTransaction
from apps.finance.services import prepare_money_transaction
from apps.sales.models import Sale
from apps.sales.services import prepare_sale
from apps.debts.models import Debt
from apps.audit.models import AuditLog
from apps.employees.models import Employee


def parse_decimal(value: str) -> Decimal:
    text = (value or '').strip().replace(' ', '').replace(',', '.')
    if not text:
        raise ValueError('Qiymat bo‘sh.')
    amount = Decimal(text)
    if amount <= 0:
        raise ValueError('Qiymat 0 dan katta bo‘lishi kerak.')
    return amount


def parse_date(value: str):
    text = (value or '').strip()
    if not text or text in ['-', 'yoq', "yo'q"]:
        return None
    for fmt in ['%d.%m.%Y', '%Y-%m-%d']:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError('Sana formati noto‘g‘ri. Masalan: 25.05.2026')

@sync_to_async
def list_partners(kind='customer'):
    qs = Partner.objects.filter(status='active')
    if kind == 'customer':
        qs = qs.filter(type__in=['customer','both'])
    elif kind == 'supplier':
        qs = qs.filter(type__in=['supplier','both'])
    return [{'id': p.id, 'title': p.name} for p in qs.order_by('name')[:50]]

@sync_to_async
def list_products(lang='uz'):
    return [{'id': p.id, 'title': p.name_ru if lang == 'ru' and p.name_ru else p.name_uz} for p in Product.objects.filter(status='active').order_by('name_uz')[:50]]

@sync_to_async
def list_units():
    return [{'id': u.id, 'title': u.symbol or u.name_uz} for u in Unit.objects.filter(status='active').order_by('code')[:50]]

@sync_to_async
def list_warehouses():
    return [{'id': w.id, 'title': w.name} for w in Warehouse.objects.filter(status='active').order_by('name')[:50]]

@sync_to_async
def create_money_from_bot(data: dict):
    employee = Employee.objects.get(id=data['employee_id'])
    partner = Partner.objects.filter(id=data.get('partner_id')).first()
    obj = MoneyTransaction(
        type=data['money_type'],
        amount=data['amount'],
        currency=data['currency'],
        payment_method=data['method'],
        partner=partner,
        employee=employee,
        description=data.get('description',''),
        comment=data.get('comment',''),
        status='pending',
    )
    prepare_money_transaction(obj)
    obj.save()
    AuditLog.objects.create(employee_id_snapshot=employee.id, telegram_id_snapshot=data.get('telegram_id'), action='telegram_money_created', entity_type='money_transaction', entity_id=str(obj.id), source='telegram_bot', new_values={'number': obj.transaction_number, 'amount': str(obj.amount), 'currency': obj.currency, 'type': obj.type, 'high_value': obj.is_high_value})
    return {'id': obj.id, 'number': obj.transaction_number, 'high_value': obj.is_high_value}

@sync_to_async
def create_sale_from_bot(data: dict):
    employee = Employee.objects.get(id=data['employee_id'])
    sale = Sale(
        customer=Partner.objects.get(id=data['customer_id']),
        sale_type='debt_sale' if data.get('payment_type') == 'debt' else 'cash_sale',
        source_warehouse=Warehouse.objects.get(id=data['warehouse_id']),
        product=Product.objects.get(id=data['product_id']),
        quantity=data['quantity'],
        unit=Unit.objects.get(id=data['unit_id']),
        price_per_unit=data['price_per_unit'],
        currency=data['currency'],
        payment_type=data['payment_type'],
        payment_method=data.get('method','cash'),
        paid_amount=data.get('paid_amount') or Decimal('0'),
        due_date=data.get('due_date'),
        employee=employee,
        comment=data.get('comment',''),
        status='pending',
    )
    prepare_sale(sale)
    sale.save()
    AuditLog.objects.create(employee_id_snapshot=employee.id, telegram_id_snapshot=data.get('telegram_id'), action='telegram_sale_created', entity_type='sale', entity_id=str(sale.id), source='telegram_bot', new_values={'number': sale.sale_number, 'total': str(sale.total_amount), 'paid': str(sale.paid_amount), 'debt': str(sale.debt_amount), 'high_value': sale.is_high_value})
    return {'id': sale.id, 'number': sale.sale_number, 'total': sale.total_amount, 'debt': sale.debt_amount, 'high_value': sale.is_high_value}

@sync_to_async
def debts_summary_text(debt_type='they_owe'):
    qs = Debt.objects.filter(debt_type=debt_type).exclude(status='closed').select_related('partner')[:20]
    if not qs:
        return 'Qarz yozuvlari topilmadi.'
    lines = []
    for d in qs:
        lines.append(f'{d.debt_number} · {d.partner.name} · qoldiq: {d.remaining_amount} {d.currency} · muddat: {d.due_date or "—"}')
    return '\n'.join(lines)
