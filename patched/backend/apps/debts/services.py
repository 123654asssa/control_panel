from __future__ import annotations
import secrets
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.audit.models import AuditLog
from apps.finance.models import MoneyTransaction
from apps.documents.services import has_required_attachment
from apps.finance.services import is_high_value, prepare_money_transaction
from .models import Debt, DebtPayment

def next_number(prefix: str, model) -> str:
    stamp = timezone.now().strftime('%Y%m%d%H%M%S')
    suffix = secrets.token_hex(2).upper()
    return f'{prefix}-{stamp}-{suffix}'

def prepare_debt(obj: Debt):
    if not obj.debt_number:
        obj.debt_number = next_number('QZ' if obj.debt_type == 'we_owe' else 'BQ', Debt)
    obj.remaining_amount = max(Decimal('0'), Decimal(str(obj.total_amount or 0)) - Decimal(str(obj.paid_amount or 0)))
    if obj.remaining_amount == 0:
        obj.status = 'closed'
    elif obj.paid_amount and obj.paid_amount > 0:
        obj.status = 'partial'
    elif obj.due_date and obj.due_date < timezone.localdate():
        obj.status = 'overdue'
    elif obj.status in ['', None, 'closed', 'partial', 'overdue']:
        obj.status = 'open'
    return obj

def create_debt(*, debt_type, partner, total_amount, currency='UZS', due_date=None, related_type='', related_id=None, employee=None, approved_by=None, comment=''):
    debt = Debt(
        debt_type=debt_type, partner=partner, total_amount=total_amount, paid_amount=0,
        currency=currency, due_date=due_date, related_type=related_type, related_id=related_id,
        created_by_employee=employee, approved_by=approved_by, approved_at=timezone.now() if approved_by else None,
        comment=comment,
    )
    prepare_debt(debt)
    debt.save()
    AuditLog.objects.create(user_id_snapshot=getattr(approved_by,'id',None), employee_id_snapshot=getattr(employee,'id',None), action='debt_created', entity_type='debt', entity_id=str(debt.id), source='system', new_values={'debt_number': debt.debt_number, 'type': debt.debt_type, 'total': str(debt.total_amount), 'currency': debt.currency})
    return debt

def prepare_debt_payment(obj: DebtPayment):
    obj.is_high_value = is_high_value(obj.amount, obj.currency)
    return obj

@transaction.atomic
def approve_debt_payment(payment: DebtPayment, user):
    payment = DebtPayment.objects.select_for_update().select_related('debt','debt__partner').get(pk=payment.pk)
    if payment.status != 'pending':
        raise ValueError('Faqat pending qarz to‘lovi tasdiqlanadi.')
    debt = Debt.objects.select_for_update().get(pk=payment.debt_id)
    if payment.currency != debt.currency:
        raise ValueError('Qarz va to‘lov valyutasi bir xil bo‘lishi kerak.')
    if Decimal(str(payment.amount)) <= 0:
        raise ValueError('To‘lov summasi 0 dan katta bo‘lishi kerak.')
    if Decimal(str(payment.amount)) > Decimal(str(debt.remaining_amount)):
        raise ValueError('To‘lov summasi qarz qoldig‘idan katta bo‘lishi mumkin emas.')
    prepare_debt_payment(payment)
    if payment.is_high_value and not has_required_attachment('debt', debt.id):
        raise ValueError('Katta summa qarz to‘lovida qarz kartasiga chek/rasm/hujjat biriktirish majburiy.')

    tx_type = 'debt_payment_paid' if debt.debt_type == 'we_owe' else 'debt_payment_received'
    tx = MoneyTransaction(
        type=tx_type,
        amount=payment.amount,
        currency=payment.currency,
        payment_method=payment.payment_method,
        partner=debt.partner,
        employee=payment.employee,
        related_type='debt',
        related_id=debt.id,
        description=f'{debt.debt_number} qarz to‘lovi',
        comment=payment.comment,
        status='approved',
        approved_by=user,
        approved_at=timezone.now(),
    )
    prepare_money_transaction(tx)
    tx.save()

    debt.paid_amount = Decimal(str(debt.paid_amount or 0)) + Decimal(str(payment.amount))
    prepare_debt(debt)
    debt.save(update_fields=['paid_amount','remaining_amount','status','updated_at'])

    payment.status = 'approved'
    payment.approved_by = user
    payment.approved_at = timezone.now()
    payment.money_transaction = tx
    payment.save(update_fields=['status','approved_by','approved_at','money_transaction','is_high_value','updated_at'])

    AuditLog.objects.create(user_id_snapshot=getattr(user,'id',None), employee_id_snapshot=getattr(payment.employee,'id',None), action='debt_payment_approved', entity_type='debt_payment', entity_id=str(payment.id), source='web', new_values={'debt': debt.debt_number, 'amount': str(payment.amount), 'remaining': str(debt.remaining_amount), 'money_transaction': tx.transaction_number})
    return payment
