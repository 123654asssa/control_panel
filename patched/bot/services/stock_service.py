from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from asgiref.sync import sync_to_async
from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.catalog.models import Product, Unit
from apps.common.models import StatusChoices
from apps.stock.models import StockEntry, StockOutput
from apps.stock.services import convert_quantity, is_high_value, prepare_entry, prepare_output
from apps.warehouses.models import Warehouse
from apps.warehouses.services import get_balance


def parse_decimal(value: str) -> Decimal:
    cleaned = (value or '').strip().replace(' ', '').replace(',', '.')
    if not cleaned:
        raise ValueError('Bo‘sh qiymat')
    try:
        number = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError('Raqam noto‘g‘ri kiritildi') from exc
    if number <= 0:
        raise ValueError('Qiymat 0 dan katta bo‘lishi kerak')
    return number


def money_decimal(value: str) -> Decimal:
    number = parse_decimal(value)
    return number.quantize(Decimal('0.01'))


def _product_title(product: Product, lang='uz') -> str:
    if lang == 'ru' and product.name_ru:
        return product.name_ru
    return product.name_uz


def _warehouse_title(warehouse: Warehouse, lang='uz') -> str:
    return warehouse.name


def _unit_title(unit: Unit, lang='uz') -> str:
    return unit.symbol or unit.name_uz


@sync_to_async
def list_products(lang='uz') -> list[dict[str, Any]]:
    qs = Product.objects.select_related('default_unit').filter(status=StatusChoices.ACTIVE).order_by('type', 'name_uz')[:80]
    return [{'id': p.id, 'title': _product_title(p, lang), 'unit': p.default_unit.symbol} for p in qs]


@sync_to_async
def list_warehouses(lang='uz') -> list[dict[str, Any]]:
    qs = Warehouse.objects.filter(status=StatusChoices.ACTIVE).order_by('type', 'name')[:80]
    return [{'id': w.id, 'title': _warehouse_title(w, lang), 'type': w.type} for w in qs]


@sync_to_async
def list_units(lang='uz') -> list[dict[str, Any]]:
    qs = Unit.objects.filter(status=StatusChoices.ACTIVE).order_by('code')[:50]
    return [{'id': u.id, 'title': _unit_title(u, lang)} for u in qs]


@sync_to_async
def get_preview_entry(data: dict) -> dict[str, Any]:
    product = Product.objects.select_related('default_unit').get(pk=data['product_id'])
    unit = Unit.objects.get(pk=data['unit_id'])
    warehouse = Warehouse.objects.get(pk=data['warehouse_id'])
    quantity = Decimal(str(data['quantity']))
    price = Decimal(str(data['price_per_unit']))
    total = (quantity * price).quantize(Decimal('0.01'))
    currency = data.get('currency', 'UZS')
    payment_type = data.get('payment_type', 'cash')
    if payment_type in ['cash', 'bank']:
        paid = total
    elif payment_type == 'debt':
        paid = Decimal('0.00')
    else:
        paid = Decimal(str(data.get('paid_amount') or '0')).quantize(Decimal('0.01'))
    if paid > total:
        raise ValueError('To‘langan summa jami summadan katta bo‘lishi mumkin emas.')
    debt = max(Decimal('0.00'), total - paid)
    base_qty = convert_quantity(quantity, unit, product.default_unit)
    return {
        'product': product.name_uz,
        'warehouse': warehouse.name,
        'quantity': quantity,
        'unit': unit.symbol,
        'base_quantity': base_qty,
        'base_unit': product.default_unit.symbol,
        'price_per_unit': price,
        'total_amount': total,
        'paid_amount': paid,
        'debt_amount': debt,
        'currency': currency,
        'payment_type': payment_type,
        'is_high_value': is_high_value(total, currency),
    }


@sync_to_async
@transaction.atomic
def create_stock_entry_from_bot(data: dict, employee_id: int, telegram_id: int) -> StockEntry:
    product = Product.objects.select_related('default_unit').get(pk=data['product_id'])
    unit = Unit.objects.get(pk=data['unit_id'])
    warehouse = Warehouse.objects.get(pk=data['warehouse_id'])
    payment_type = data.get('payment_type', 'cash')
    quantity = Decimal(str(data['quantity']))
    price = Decimal(str(data['price_per_unit']))
    total = (quantity * price).quantize(Decimal('0.01'))
    if payment_type in ['cash', 'bank']:
        paid = total
    elif payment_type == 'debt':
        paid = Decimal('0.00')
    else:
        paid = Decimal(str(data.get('paid_amount') or '0')).quantize(Decimal('0.01'))
    if paid > total:
        raise ValueError('To‘langan summa jami summadan katta bo‘lishi mumkin emas.')

    entry = StockEntry(
        supplier_name=(data.get('supplier_name') or '').strip(),
        warehouse=warehouse,
        product=product,
        quantity=quantity,
        unit=unit,
        base_unit=product.default_unit,
        price_per_unit=price,
        currency=data.get('currency', 'UZS'),
        payment_type=payment_type,
        paid_amount=paid,
        vehicle_number=(data.get('vehicle_number') or '').strip(),
        driver_name=(data.get('driver_name') or '').strip(),
        document_number=(data.get('document_number') or '').strip(),
        comment=(data.get('comment') or '').strip(),
        employee_id=employee_id,
        status='pending',
    )
    entry = prepare_entry(entry)
    if not entry.entry_number:
        from apps.stock.services import next_number
        entry.entry_number = next_number('KR', StockEntry)
    if entry.is_high_value and (not entry.document_number or not entry.comment):
        raise ValueError('Katta summa uchun hujjat raqami va izoh majburiy.')
    entry.save()
    AuditLog.objects.create(
        employee_id_snapshot=employee_id,
        telegram_id_snapshot=telegram_id,
        action='bot_stock_entry_created',
        entity_type='stock_entry',
        entity_id=str(entry.id),
        source='telegram_bot',
        new_values={
            'entry_number': entry.entry_number,
            'product': entry.product.name_uz,
            'warehouse': entry.warehouse.name,
            'quantity': str(entry.quantity),
            'total_amount': str(entry.total_amount),
            'is_high_value': entry.is_high_value,
        },
    )
    return entry


OUTPUT_TYPE_LABELS_UZ = {
    'production': 'Ishlab chiqarishga',
    'sale': 'Savdoga',
    'debt_sale': 'Nasiya savdoga',
    'transfer': 'Omborlararo',
    'waste': 'Chiqindi',
    'return': 'Qaytarish',
    'other': 'Boshqa',
}
OUTPUT_TYPE_LABELS_RU = {
    'production': 'В производство',
    'sale': 'Продажа',
    'debt_sale': 'Продажа в долг',
    'transfer': 'Между складами',
    'waste': 'Отходы',
    'return': 'Возврат',
    'other': 'Другое',
}


def output_type_options(lang='uz') -> list[dict[str, str]]:
    labels = OUTPUT_TYPE_LABELS_RU if lang == 'ru' else OUTPUT_TYPE_LABELS_UZ
    return [{'id': code, 'title': title} for code, title in labels.items()]


@sync_to_async
def get_preview_output(data: dict) -> dict[str, Any]:
    product = Product.objects.select_related('default_unit').get(pk=data['product_id'])
    unit = Unit.objects.get(pk=data['unit_id'])
    warehouse = Warehouse.objects.get(pk=data['warehouse_id'])
    quantity = Decimal(str(data['quantity']))
    base_qty = convert_quantity(quantity, unit, product.default_unit)
    current = get_balance(warehouse, product)
    return {
        'product': product.name_uz,
        'warehouse': warehouse.name,
        'quantity': quantity,
        'unit': unit.symbol,
        'base_quantity': base_qty,
        'base_unit': product.default_unit.symbol,
        'current_balance': current,
        'has_enough': current >= base_qty,
        'output_type': data.get('output_type', 'production'),
    }


@sync_to_async
@transaction.atomic
def create_stock_output_from_bot(data: dict, employee_id: int, telegram_id: int) -> StockOutput:
    product = Product.objects.select_related('default_unit').get(pk=data['product_id'])
    unit = Unit.objects.get(pk=data['unit_id'])
    warehouse = Warehouse.objects.get(pk=data['warehouse_id'])
    quantity = Decimal(str(data['quantity']))
    base_qty = convert_quantity(quantity, unit, product.default_unit)
    current = get_balance(warehouse, product)
    if current < base_qty:
        raise ValueError(f'Omborda yetarli qoldiq yo‘q. Hozirgi qoldiq: {current} {product.default_unit.symbol}')

    output = StockOutput(
        warehouse=warehouse,
        product=product,
        quantity=quantity,
        unit=unit,
        base_unit=product.default_unit,
        output_type=data.get('output_type', 'production'),
        receiver_name=(data.get('receiver_name') or '').strip(),
        purpose=(data.get('purpose') or '').strip(),
        comment=(data.get('comment') or '').strip(),
        employee_id=employee_id,
        status='pending',
    )
    output = prepare_output(output)
    if not output.output_number:
        from apps.stock.services import next_number
        output.output_number = next_number('CH', StockOutput)
    output.save()
    AuditLog.objects.create(
        employee_id_snapshot=employee_id,
        telegram_id_snapshot=telegram_id,
        action='bot_stock_output_created',
        entity_type='stock_output',
        entity_id=str(output.id),
        source='telegram_bot',
        new_values={
            'output_number': output.output_number,
            'product': output.product.name_uz,
            'warehouse': output.warehouse.name,
            'quantity': str(output.quantity),
            'output_type': output.output_type,
        },
    )
    return output


@sync_to_async
def get_balances_text(lang='uz', limit=30) -> str:
    from apps.stock.models import StockLedger
    rows = StockLedger.objects.filter(status='approved').select_related('warehouse', 'product', 'base_unit').order_by('warehouse__name', 'product__name_uz')
    balances = {}
    for row in rows:
        key = (row.warehouse.name, row.product.name_uz, row.base_unit.symbol)
        balances.setdefault(key, Decimal('0'))
        if row.direction == 'in':
            balances[key] += row.base_quantity
        else:
            balances[key] -= row.base_quantity
    if not balances:
        return 'Ombor qoldig‘i hali yo‘q.' if lang == 'uz' else 'Остатков склада пока нет.'
    lines = ['🏚 <b>Ombor qoldiqlari</b>' if lang == 'uz' else '🏚 <b>Остатки склада</b>']
    count = 0
    for (warehouse, product, unit), qty in balances.items():
        if qty == 0:
            continue
        count += 1
        if count > limit:
            lines.append('…')
            break
        lines.append(f'• {warehouse}: {product} — <b>{qty}</b> {unit}')
    return '\n'.join(lines)


@sync_to_async
def get_my_today_reports(employee_id: int, lang='uz') -> str:
    today = timezone.localdate()
    entries = StockEntry.objects.filter(employee_id=employee_id, created_at__date=today).select_related('product','warehouse')[:20]
    outputs = StockOutput.objects.filter(employee_id=employee_id, created_at__date=today).select_related('product','warehouse')[:20]
    lines = ['📋 <b>Bugungi hisobotlarim</b>' if lang == 'uz' else '📋 <b>Мои отчёты за сегодня</b>']
    if not entries and not outputs:
        lines.append('Bugun hali hisobot kiritmagansiz.' if lang == 'uz' else 'Сегодня отчётов пока нет.')
        return '\n'.join(lines)
    if entries:
        lines.append('\n🌾 <b>Kirimlar</b>' if lang == 'uz' else '\n🌾 <b>Приходы</b>')
        for e in entries:
            lines.append(f'• {e.entry_number or e.id}: {e.product.name_uz} {e.quantity} {e.unit.symbol} — {e.status}')
    if outputs:
        lines.append('\n📦 <b>Chiqimlar</b>' if lang == 'uz' else '\n📦 <b>Расходы</b>')
        for o in outputs:
            lines.append(f'• {o.output_number or o.id}: {o.product.name_uz} {o.quantity} {o.unit.symbol} — {o.status}')
    return '\n'.join(lines)
