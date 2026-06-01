from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Optional

from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.approvals.services import get_target, snapshot
from .models import CorrectionLedger, CorrectionRequest

SAFE_DIRECT_FIELDS = {
    'comment','document_number','vehicle_number','driver_name','supplier_name','receiver_name','purpose',
    'description','payment_method','due_date','rejected_reason'
}

# Approved yozuvlarda ham correction orqali xavfsiz qo‘llash mumkin bo‘lgan meta maydonlar.
SAFE_APPROVED_META_FIELDS = {'comment', 'description', 'due_date'}


def D(value: Any, default: str = '0') -> Decimal:
    if value is None or value == '':
        value = default
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f'Raqam noto‘g‘ri: {value}')


def money_q(value: Any) -> Decimal:
    return D(value).quantize(Decimal('0.01'))


def qty_q(value: Any) -> Decimal:
    return D(value).quantize(Decimal('0.001'))


def dec_to_str(value: Any) -> str:
    if value is None:
        return '0'
    return str(Decimal(str(value)))


def create_correction_request(*, entity_type, entity_id, reason, new_data, requested_by_user=None, requested_by_employee=None):
    obj = get_target(entity_type, entity_id)
    old = snapshot(obj)
    req = CorrectionRequest.objects.create(
        target_entity_type=entity_type,
        target_entity_id=entity_id,
        target_status_before=getattr(obj, 'status', ''),
        requested_by_user=requested_by_user,
        requested_by_employee=requested_by_employee,
        reason=reason,
        old_data=old,
        new_data=new_data,
        status='pending',
        requires_domain_adjustment=getattr(obj, 'status', '') == 'approved',
    )
    AuditLog.objects.create(
        user_id_snapshot=getattr(requested_by_user, 'id', None),
        employee_id_snapshot=getattr(requested_by_employee, 'id', None),
        action='correction_requested', entity_type='correction_request', entity_id=str(req.id), source='web',
        new_values={'target': f'{entity_type}:{entity_id}', 'requires_domain_adjustment': req.requires_domain_adjustment, 'new_data': new_data},
    )
    return req


def _apply_simple_fields(obj, data):
    changed = []
    for key, value in data.items():
        if not hasattr(obj, key):
            raise ValueError(f'{key} maydoni targetda mavjud emas.')
        if key not in SAFE_DIRECT_FIELDS:
            raise ValueError(f'{key} maydoni bevosita o‘zgartirilmaydi. Miqdor/summa/qoldiq uchun domain correction ledger ishlatiladi.')
        setattr(obj, key, value)
        changed.append(key)
    if changed:
        obj.save(update_fields=changed + ['updated_at'])
    return changed


@transaction.atomic
def approve_correction(req: CorrectionRequest, user, comment=''):
    req = CorrectionRequest.objects.select_for_update().get(pk=req.pk)
    if req.status != 'pending':
        raise ValueError('Faqat pending correction tasdiqlanadi.')
    obj = get_target(req.target_entity_type, req.target_entity_id)
    current_status = getattr(obj, 'status', '')
    if current_status == 'approved':
        req.status = 'approved'
        req.requires_domain_adjustment = True
        req.approved_by = user
        req.approved_at = timezone.now()
        req.decision_comment = comment or 'Tasdiqlandi. Approved yozuv Phase 8 domain correction ledger orqali qo‘llanadi.'
        req.save(update_fields=['status','requires_domain_adjustment','approved_by','approved_at','decision_comment','updated_at'])
        AuditLog.objects.create(
            user_id_snapshot=getattr(user,'id',None), action='correction_approved_waiting_domain_adjustment',
            entity_type='correction_request', entity_id=str(req.id), source='web', old_values=req.old_data, new_values=req.new_data,
        )
        return req

    changed = _apply_simple_fields(obj, req.new_data)
    req.status = 'applied'
    req.requires_domain_adjustment = False
    req.approved_by = user
    req.approved_at = timezone.now()
    req.applied_at = timezone.now()
    req.decision_comment = comment or 'Qo‘llandi'
    req.save(update_fields=['status','requires_domain_adjustment','approved_by','approved_at','applied_at','decision_comment','updated_at'])
    AuditLog.objects.create(
        user_id_snapshot=getattr(user,'id',None), action='correction_applied', entity_type='correction_request', entity_id=str(req.id), source='web',
        old_values=req.old_data, new_values={'target': f'{req.target_entity_type}:{req.target_entity_id}', 'changed_fields': changed, 'new_data': req.new_data},
    )
    return req


@transaction.atomic
def reject_correction(req: CorrectionRequest, user, reason=''):
    req = CorrectionRequest.objects.select_for_update().get(pk=req.pk)
    if req.status not in ['pending', 'approved']:
        raise ValueError('Faqat pending yoki domain adjustment kutayotgan correction rad etiladi.')
    req.status = 'rejected'
    req.requires_domain_adjustment = False
    req.approved_by = user
    req.approved_at = timezone.now()
    req.decision_comment = reason or 'Rad etildi'
    req.save(update_fields=['status','requires_domain_adjustment','approved_by','approved_at','decision_comment','updated_at'])
    AuditLog.objects.create(user_id_snapshot=getattr(user,'id',None), action='correction_rejected', entity_type='correction_request', entity_id=str(req.id), source='web', new_values={'reason': req.decision_comment})
    return req


def _sum_prior_delta(entity_type: str, entity_id: int, key: str) -> Decimal:
    total = Decimal('0')
    rows = CorrectionLedger.objects.filter(target_entity_type=entity_type, target_entity_id=entity_id)
    for row in rows:
        raw = (row.delta_values or {}).get(key)
        if raw not in [None, '']:
            total += D(raw)
    return total


def _ledger(req: CorrectionRequest, *, domain: str, action: str, direction: str = 'none', amount=None, money_amount=None, currency='', old=None, new=None, delta=None, note='', applied_by=None, stock_ledger=None, money_transaction=None, debt=None) -> CorrectionLedger:
    return CorrectionLedger.objects.create(
        correction_request=req,
        target_entity_type=req.target_entity_type,
        target_entity_id=req.target_entity_id,
        domain=domain,
        action=action,
        direction=direction,
        amount=amount,
        money_amount=money_amount,
        currency=currency or '',
        old_values=old or {},
        new_values=new or {},
        delta_values=delta or {},
        note=note,
        applied_by=applied_by,
        applied_at=timezone.now(),
        stock_ledger=stock_ledger,
        money_transaction=money_transaction,
        debt=debt,
    )


def _create_money_delta(req: CorrectionRequest, *, user, original_type: str, delta: Decimal, currency: str, partner=None, employee=None, related_type='', related_id=None, description=''):
    from apps.finance.models import MoneyTransaction
    from apps.finance.services import prepare_money_transaction

    delta = money_q(delta)
    if delta == 0:
        return None
    inflow_types = {'money_in','debt_payment_received','sale_payment','refund'}
    outflow_types = {'money_out','debt_payment_paid','purchase_payment','expense'}
    original_in = original_type in inflow_types
    original_out = original_type in outflow_types
    if delta > 0:
        tx_type = 'money_in' if original_in else 'money_out' if original_out else 'correction'
    else:
        tx_type = 'money_out' if original_in else 'money_in' if original_out else 'correction'
    tx = MoneyTransaction(
        type=tx_type,
        amount=abs(delta),
        currency=currency,
        payment_method='cash',
        partner=partner,
        employee=employee,
        related_type=related_type or 'correction_request',
        related_id=related_id or req.id,
        description=description or f'{req.request_number} correction pul farqi',
        comment=f'Correction: {req.request_number}. Asl tur: {original_type}. Delta: {delta}',
        status='approved',
        approved_by=user,
        approved_at=timezone.now(),
    )
    prepare_money_transaction(tx)
    tx.save()
    return tx


def _apply_debt_total_delta(req: CorrectionRequest, *, user, debt, delta: Decimal, note: str):
    from apps.debts.services import prepare_debt

    delta = money_q(delta)
    if not debt or delta == 0:
        return None
    debt = debt.__class__.objects.select_for_update().get(pk=debt.pk)
    old = {'total_amount': dec_to_str(debt.total_amount), 'paid_amount': dec_to_str(debt.paid_amount), 'remaining_amount': dec_to_str(debt.remaining_amount), 'status': debt.status}
    new_total = money_q(D(debt.total_amount) + delta)
    new_remaining = money_q(D(debt.remaining_amount) + delta)
    if new_total < 0:
        raise ValueError('Qarz jami summasi 0 dan kichik bo‘lib qolishi mumkin emas.')
    if new_remaining < 0:
        raise ValueError('Qarz qoldig‘i 0 dan kichik bo‘lib qolmoqda. Avval qarz to‘lovlarini tekshiring.')
    debt.total_amount = new_total
    debt.remaining_amount = new_remaining
    prepare_debt(debt)
    debt.save(update_fields=['total_amount','remaining_amount','status','updated_at'])
    return _ledger(
        req, domain='debt', action='debt_total_delta', direction='increase' if delta > 0 else 'decrease',
        money_amount=abs(delta), currency=debt.currency, old=old,
        new={'total_amount': dec_to_str(debt.total_amount), 'paid_amount': dec_to_str(debt.paid_amount), 'remaining_amount': dec_to_str(debt.remaining_amount), 'status': debt.status},
        delta={'debt_total_delta': dec_to_str(delta), 'debt_remaining_delta': dec_to_str(delta)}, note=note, applied_by=user, debt=debt,
    )


def _apply_debt_payment_delta(req: CorrectionRequest, *, user, debt, delta: Decimal, employee=None, note=''):
    from apps.debts.services import prepare_debt

    delta = money_q(delta)
    if not debt or delta == 0:
        return None
    debt = debt.__class__.objects.select_for_update().get(pk=debt.pk)
    old = {'total_amount': dec_to_str(debt.total_amount), 'paid_amount': dec_to_str(debt.paid_amount), 'remaining_amount': dec_to_str(debt.remaining_amount), 'status': debt.status}
    new_paid = money_q(D(debt.paid_amount) + delta)
    new_remaining = money_q(D(debt.remaining_amount) - delta)
    if new_paid < 0:
        raise ValueError('Qarz bo‘yicha to‘langan summa 0 dan kichik bo‘lib qolishi mumkin emas.')
    if new_remaining < 0:
        raise ValueError('To‘lov correction qarz qoldig‘idan oshib ketmoqda.')
    debt.paid_amount = new_paid
    debt.remaining_amount = new_remaining
    prepare_debt(debt)
    debt.save(update_fields=['paid_amount','remaining_amount','status','updated_at'])
    return _ledger(
        req, domain='debt', action='debt_payment_delta', direction='increase' if delta > 0 else 'decrease',
        money_amount=abs(delta), currency=debt.currency, old=old,
        new={'total_amount': dec_to_str(debt.total_amount), 'paid_amount': dec_to_str(debt.paid_amount), 'remaining_amount': dec_to_str(debt.remaining_amount), 'status': debt.status},
        delta={'debt_paid_delta': dec_to_str(delta), 'debt_remaining_delta': dec_to_str(-delta)}, note=note, applied_by=user, debt=debt,
    )


def _maybe_apply_meta(req: CorrectionRequest, obj, user):
    changed = []
    for key, value in (req.new_data or {}).items():
        if key in SAFE_APPROVED_META_FIELDS and hasattr(obj, key):
            old_val = getattr(obj, key)
            if str(old_val) != str(value):
                setattr(obj, key, value)
                changed.append(key)
    if changed:
        obj.save(update_fields=changed + ['updated_at'])
        _ledger(
            req, domain='meta', action='metadata_update', direction='none', old=req.old_data, new={k: req.new_data.get(k) for k in changed},
            delta={'changed_fields': changed}, note='Approved yozuvda xavfsiz meta maydonlar correction qilindi.', applied_by=user,
        )
    return changed


def _apply_stock_quantity_delta(req: CorrectionRequest, *, user, obj, entity_kind: str, new_quantity=None, new_unit=None):
    from apps.stock.models import StockLedger
    from apps.stock.services import convert_quantity
    from apps.warehouses.services import get_balance

    if new_quantity in [None, '']:
        return None
    unit = new_unit or obj.unit
    new_base = qty_q(convert_quantity(new_quantity, unit, obj.base_unit))
    current_effective = qty_q(D(obj.base_quantity) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_base_quantity_delta'))
    target_delta = qty_q(new_base - current_effective)
    if target_delta == 0:
        return None

    # Entry miqdori oshsa omborga kirim, output/sale miqdori oshsa ombordan chiqim.
    if entity_kind == 'in':
        stock_direction = 'in' if target_delta > 0 else 'out'
    else:
        stock_direction = 'out' if target_delta > 0 else 'in'

    amount = abs(target_delta)
    if stock_direction == 'out':
        balance = get_balance(obj.warehouse if hasattr(obj, 'warehouse') else obj.source_warehouse, obj.product)
        if balance < amount:
            raise ValueError(f'Correction uchun omborda yetarli qoldiq yo‘q. Hozirgi qoldiq: {balance}')

    warehouse = obj.warehouse if hasattr(obj, 'warehouse') else obj.source_warehouse
    ledger = StockLedger.objects.create(
        warehouse=warehouse,
        product=obj.product,
        operation_type='correction',
        direction=stock_direction,
        quantity=amount,
        unit=obj.base_unit,
        base_quantity=amount,
        base_unit=obj.base_unit,
        source_type='correction_request',
        source_id=req.id,
        employee=getattr(obj, 'employee', None),
        status='approved',
        approved_by=user,
        approved_at=timezone.now(),
        note=f'{req.request_number} domain correction: {req.target_entity_type} #{req.target_entity_id}',
    )
    return _ledger(
        req, domain='stock', action='stock_quantity_delta', direction=stock_direction, amount=amount,
        old={'effective_base_quantity': dec_to_str(current_effective), 'base_unit': str(obj.base_unit)},
        new={'requested_base_quantity': dec_to_str(new_base), 'base_unit': str(obj.base_unit)},
        delta={'target_base_quantity_delta': dec_to_str(target_delta), 'stock_direction': stock_direction, 'stock_base_quantity_delta': dec_to_str(amount)},
        note='Ombor qoldig‘i approved yozuvni buzmasdan correction ledger orqali moslandi.', applied_by=user, stock_ledger=ledger,
    )


def _find_related_debt(related_type: str, related_id: int):
    from apps.debts.models import Debt
    return Debt.objects.filter(related_type=related_type, related_id=related_id).order_by('-id').first()


def _apply_stock_entry_correction(req: CorrectionRequest, user):
    from apps.stock.models import StockEntry
    from apps.partners.models import Partner
    from apps.partners.services import normalize_partner_name
    from apps.debts.services import create_debt

    entry = StockEntry.objects.select_for_update().select_related('product','unit','base_unit','warehouse','employee').get(pk=req.target_entity_id)
    data = req.new_data or {}
    new_quantity = data.get('quantity')
    new_unit = entry.unit
    if data.get('unit_id'):
        from apps.catalog.models import Unit
        new_unit = Unit.objects.get(pk=data['unit_id'])
    _apply_stock_quantity_delta(req, user=user, obj=entry, entity_kind='in', new_quantity=new_quantity, new_unit=new_unit)

    effective_qty = D(entry.quantity) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_quantity_delta')
    requested_qty = D(new_quantity) if new_quantity not in [None, ''] else effective_qty
    # target quantity delta faqat audit uchun: base delta alohida saqlandi, oddiy quantity turli birlikda bo‘lishi mumkin.
    if new_quantity not in [None, '']:
        _last = req.ledgers.filter(action='stock_quantity_delta').last()
        if _last:
            _last.delta_values = {**(_last.delta_values or {}), 'target_quantity_delta': dec_to_str(requested_qty - effective_qty)}
            _last.save(update_fields=['delta_values','updated_at'])

    effective_total = money_q(D(entry.total_amount) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_total_amount_delta'))
    effective_paid = money_q(D(entry.paid_amount) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_paid_amount_delta'))
    price = D(data.get('price_per_unit', entry.price_per_unit))
    new_total = money_q(data.get('total_amount')) if data.get('total_amount') not in [None, ''] else money_q(requested_qty * price)
    new_paid = money_q(data.get('paid_amount')) if data.get('paid_amount') not in [None, ''] else effective_paid
    total_delta = money_q(new_total - effective_total)
    paid_delta = money_q(new_paid - effective_paid)

    if paid_delta != 0:
        partner = None
        if entry.supplier_name:
            partner = Partner.objects.filter(normalized_name=normalize_partner_name(entry.supplier_name)).first()
        tx = _create_money_delta(req, user=user, original_type='purchase_payment', delta=paid_delta, currency=entry.currency, partner=partner, employee=entry.employee, related_type='correction_request', related_id=req.id, description=f'{req.request_number} xarid puli correction')
        _ledger(req, domain='finance', action='money_delta', direction='out' if paid_delta > 0 else 'in', money_amount=abs(paid_delta), currency=entry.currency, old={'effective_paid_amount': dec_to_str(effective_paid)}, new={'requested_paid_amount': dec_to_str(new_paid)}, delta={'target_paid_amount_delta': dec_to_str(paid_delta)}, note='Xomashyo kirim to‘langan summasi correction qilindi.', applied_by=user, money_transaction=tx)

    debt_delta = money_q((new_total - new_paid) - (effective_total - effective_paid))
    if debt_delta != 0:
        debt = _find_related_debt('stock_entry', entry.id)
        if debt:
            _apply_debt_total_delta(req, user=user, debt=debt, delta=debt_delta, note='Xomashyo kirim qarz qoldig‘i correction qilindi.')
        elif debt_delta > 0 and entry.supplier_name:
            partner = Partner.objects.filter(normalized_name=normalize_partner_name(entry.supplier_name)).first()
            if not partner:
                partner = Partner.objects.create(name=entry.supplier_name.strip(), type='supplier')
            debt = create_debt(debt_type='we_owe', partner=partner, total_amount=debt_delta, currency=entry.currency, related_type='stock_entry', related_id=entry.id, employee=entry.employee, approved_by=user, comment=f'{req.request_number} correction orqali ochilgan qarz')
            _ledger(req, domain='debt', action='debt_total_delta', direction='increase', money_amount=debt_delta, currency=entry.currency, delta={'debt_total_delta': dec_to_str(debt_delta)}, note='Correction sabab yangi qarz ochildi.', applied_by=user, debt=debt)
        else:
            raise ValueError('Qarz kamaytirish kerak, lekin bog‘langan qarz topilmadi.')

    if total_delta != 0:
        _ledger(req, domain='finance', action='money_delta', direction='increase' if total_delta > 0 else 'decrease', money_amount=abs(total_delta), currency=entry.currency, old={'effective_total_amount': dec_to_str(effective_total)}, new={'requested_total_amount': dec_to_str(new_total)}, delta={'target_total_amount_delta': dec_to_str(total_delta)}, note='Xomashyo kirim umumiy summasi correction audit iziga yozildi.', applied_by=user)

    _maybe_apply_meta(req, entry, user)


def _apply_stock_output_correction(req: CorrectionRequest, user):
    from apps.stock.models import StockOutput
    output = StockOutput.objects.select_for_update().select_related('product','unit','base_unit','warehouse','employee').get(pk=req.target_entity_id)
    data = req.new_data or {}
    unit = output.unit
    if data.get('unit_id'):
        from apps.catalog.models import Unit
        unit = Unit.objects.get(pk=data['unit_id'])
    _apply_stock_quantity_delta(req, user=user, obj=output, entity_kind='out', new_quantity=data.get('quantity'), new_unit=unit)
    _maybe_apply_meta(req, output, user)


def _apply_sale_correction(req: CorrectionRequest, user):
    from apps.sales.models import Sale
    sale = Sale.objects.select_for_update().select_related('product','unit','base_unit','source_warehouse','customer','employee').get(pk=req.target_entity_id)
    data = req.new_data or {}
    unit = sale.unit
    if data.get('unit_id'):
        from apps.catalog.models import Unit
        unit = Unit.objects.get(pk=data['unit_id'])
    _apply_stock_quantity_delta(req, user=user, obj=sale, entity_kind='out', new_quantity=data.get('quantity'), new_unit=unit)

    effective_qty = D(sale.quantity) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_quantity_delta')
    requested_qty = D(data.get('quantity')) if data.get('quantity') not in [None, ''] else effective_qty
    if data.get('quantity') not in [None, '']:
        _last = req.ledgers.filter(action='stock_quantity_delta').last()
        if _last:
            _last.delta_values = {**(_last.delta_values or {}), 'target_quantity_delta': dec_to_str(requested_qty - effective_qty)}
            _last.save(update_fields=['delta_values','updated_at'])

    effective_total = money_q(D(sale.total_amount) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_total_amount_delta'))
    effective_paid = money_q(D(sale.paid_amount) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_paid_amount_delta'))
    price = D(data.get('price_per_unit', sale.price_per_unit))
    new_total = money_q(data.get('total_amount')) if data.get('total_amount') not in [None, ''] else money_q(requested_qty * price)
    new_paid = money_q(data.get('paid_amount')) if data.get('paid_amount') not in [None, ''] else effective_paid
    total_delta = money_q(new_total - effective_total)
    paid_delta = money_q(new_paid - effective_paid)

    if paid_delta != 0:
        tx = _create_money_delta(req, user=user, original_type='sale_payment', delta=paid_delta, currency=sale.currency, partner=sale.customer, employee=sale.employee, related_type='correction_request', related_id=req.id, description=f'{req.request_number} savdo puli correction')
        _ledger(req, domain='finance', action='money_delta', direction='in' if paid_delta > 0 else 'out', money_amount=abs(paid_delta), currency=sale.currency, old={'effective_paid_amount': dec_to_str(effective_paid)}, new={'requested_paid_amount': dec_to_str(new_paid)}, delta={'target_paid_amount_delta': dec_to_str(paid_delta)}, note='Savdo olingan puli correction qilindi.', applied_by=user, money_transaction=tx)

    debt_delta = money_q((new_total - new_paid) - (effective_total - effective_paid))
    if debt_delta != 0:
        debt = _find_related_debt('sale', sale.id)
        if debt:
            _apply_debt_total_delta(req, user=user, debt=debt, delta=debt_delta, note='Savdo qarzi correction qilindi.')
        elif debt_delta > 0:
            from apps.debts.services import create_debt
            debt = create_debt(debt_type='they_owe', partner=sale.customer, total_amount=debt_delta, currency=sale.currency, due_date=sale.due_date, related_type='sale', related_id=sale.id, employee=sale.employee, approved_by=user, comment=f'{req.request_number} correction orqali ochilgan mijoz qarzi')
            _ledger(req, domain='debt', action='debt_total_delta', direction='increase', money_amount=debt_delta, currency=sale.currency, delta={'debt_total_delta': dec_to_str(debt_delta)}, note='Correction sabab yangi mijoz qarzi ochildi.', applied_by=user, debt=debt)
        else:
            raise ValueError('Savdo qarzini kamaytirish kerak, lekin bog‘langan qarz topilmadi.')

    if total_delta != 0:
        _ledger(req, domain='finance', action='money_delta', direction='increase' if total_delta > 0 else 'decrease', money_amount=abs(total_delta), currency=sale.currency, old={'effective_total_amount': dec_to_str(effective_total)}, new={'requested_total_amount': dec_to_str(new_total)}, delta={'target_total_amount_delta': dec_to_str(total_delta)}, note='Savdo umumiy summasi correction audit iziga yozildi.', applied_by=user)

    _maybe_apply_meta(req, sale, user)


def _apply_money_transaction_correction(req: CorrectionRequest, user):
    from apps.finance.models import MoneyTransaction
    tx0 = MoneyTransaction.objects.select_for_update().select_related('partner','employee').get(pk=req.target_entity_id)
    data = req.new_data or {}
    if 'amount' not in data:
        _maybe_apply_meta(req, tx0, user)
        return
    effective = money_q(D(tx0.amount) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_amount_delta'))
    new_amount = money_q(data.get('amount'))
    delta = money_q(new_amount - effective)
    if delta != 0:
        tx = _create_money_delta(req, user=user, original_type=tx0.type, delta=delta, currency=tx0.currency, partner=tx0.partner, employee=tx0.employee, related_type='correction_request', related_id=req.id, description=f'{req.request_number} pul operatsiyasi correction')
        _ledger(req, domain='finance', action='money_delta', direction='increase' if delta > 0 else 'decrease', money_amount=abs(delta), currency=tx0.currency, old={'effective_amount': dec_to_str(effective)}, new={'requested_amount': dec_to_str(new_amount)}, delta={'target_amount_delta': dec_to_str(delta)}, note='Approved pul operatsiyasi farqi alohida transaction bilan yozildi.', applied_by=user, money_transaction=tx)
    _maybe_apply_meta(req, tx0, user)


def _apply_debt_payment_correction(req: CorrectionRequest, user):
    from apps.debts.models import DebtPayment
    payment = DebtPayment.objects.select_for_update().select_related('debt','debt__partner','employee').get(pk=req.target_entity_id)
    data = req.new_data or {}
    if 'amount' not in data:
        _maybe_apply_meta(req, payment, user)
        return
    effective = money_q(D(payment.amount) + _sum_prior_delta(req.target_entity_type, req.target_entity_id, 'target_payment_amount_delta'))
    new_amount = money_q(data.get('amount'))
    delta = money_q(new_amount - effective)
    if delta != 0:
        original_type = 'debt_payment_paid' if payment.debt.debt_type == 'we_owe' else 'debt_payment_received'
        tx = _create_money_delta(req, user=user, original_type=original_type, delta=delta, currency=payment.currency, partner=payment.debt.partner, employee=payment.employee, related_type='correction_request', related_id=req.id, description=f'{req.request_number} qarz to‘lovi correction')
        _ledger(req, domain='finance', action='money_delta', direction='out' if (original_type == 'debt_payment_paid' and delta > 0) else 'in' if (original_type == 'debt_payment_received' and delta > 0) else 'decrease', money_amount=abs(delta), currency=payment.currency, delta={'target_payment_amount_delta': dec_to_str(delta)}, note='Qarz to‘lovi pul harakati correction qilindi.', applied_by=user, money_transaction=tx)
        _apply_debt_payment_delta(req, user=user, debt=payment.debt, delta=delta, employee=payment.employee, note='Qarz to‘lovi correction sabab qarz qoldig‘i moslandi.')
    _maybe_apply_meta(req, payment, user)


def _apply_debt_correction(req: CorrectionRequest, user):
    from apps.debts.models import Debt
    from apps.debts.services import prepare_debt
    debt = Debt.objects.select_for_update().get(pk=req.target_entity_id)
    data = req.new_data or {}
    if 'total_amount' in data:
        new_total = money_q(data.get('total_amount'))
        delta = money_q(new_total - D(debt.total_amount))
        _apply_debt_total_delta(req, user=user, debt=debt, delta=delta, note='Qarz jami summasi correction qilindi.')
        debt = Debt.objects.select_for_update().get(pk=req.target_entity_id)
    changed = []
    for key in ['due_date', 'comment']:
        if key in data and hasattr(debt, key):
            setattr(debt, key, data[key])
            changed.append(key)
    if changed:
        prepare_debt(debt)
        debt.save(update_fields=changed + ['status','updated_at'])
        _ledger(req, domain='meta', action='metadata_update', direction='none', old=req.old_data, new={k: data.get(k) for k in changed}, delta={'changed_fields': changed}, note='Qarz meta maydonlari correction qilindi.', applied_by=user, debt=debt)


DOMAIN_APPLIERS = {
    'stock_entry': _apply_stock_entry_correction,
    'stock_output': _apply_stock_output_correction,
    'sale': _apply_sale_correction,
    'money_transaction': _apply_money_transaction_correction,
    'debt_payment': _apply_debt_payment_correction,
    'debt': _apply_debt_correction,
}


@transaction.atomic
def apply_domain_correction(req: CorrectionRequest, user, comment=''):
    req = CorrectionRequest.objects.select_for_update().get(pk=req.pk)
    if req.status != 'approved' or not req.requires_domain_adjustment:
        raise ValueError('Faqat tasdiqlangan va domain adjustment kutayotgan correction qo‘llanadi.')
    if req.ledgers.exists():
        raise ValueError('Bu correction bo‘yicha ledger allaqachon yaratilgan. Qayta qo‘llash bloklandi.')
    obj = get_target(req.target_entity_type, req.target_entity_id)
    if getattr(obj, 'status', '') != 'approved' and req.target_entity_type not in ['debt']:
        raise ValueError('Domain correction faqat approved yozuvlar uchun qo‘llanadi.')
    applier = DOMAIN_APPLIERS.get(req.target_entity_type)
    if not applier:
        raise ValueError(f'{req.target_entity_type} uchun domain correction qo‘llab-quvvatlanmaydi.')
    applier(req, user)
    if not req.ledgers.exists():
        # Faqat meta yoki haqiqiy farq yo‘q bo‘lgan holatlar uchun iz qoldiramiz.
        _ledger(req, domain='meta', action='metadata_update', direction='none', old=req.old_data, new=req.new_data, delta={'noop': True}, note='Qiymatlarda hisobga ta’sir qiladigan farq topilmadi.', applied_by=user)
    req.status = 'applied'
    req.requires_domain_adjustment = False
    req.applied_at = timezone.now()
    if comment:
        req.decision_comment = (req.decision_comment + '\n' if req.decision_comment else '') + comment
    req.save(update_fields=['status','requires_domain_adjustment','applied_at','decision_comment','updated_at'])
    AuditLog.objects.create(
        user_id_snapshot=getattr(user,'id',None), action='domain_correction_applied', entity_type='correction_request', entity_id=str(req.id), source='web',
        old_values=req.old_data, new_values={'new_data': req.new_data, 'ledger_count': req.ledgers.count(), 'target': f'{req.target_entity_type}:{req.target_entity_id}'},
    )
    return req
