from __future__ import annotations
from decimal import Decimal

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from keyboards.choice_keyboards import cancel_keyboard, choice_keyboard
from keyboards.main_menu import main_menu_keyboard
from services.employee_service import get_active_buttons, get_employee_context
from services.finance_sales_service import (
    create_money_from_bot, create_sale_from_bot, debts_summary_text,
    list_partners, list_products, list_units, list_warehouses,
    parse_date, parse_decimal,
)
from states.finance_sales_states import MoneyFlow, SaleFlow

router = Router()
CONFIRM_UZ = '✅ Tasdiqlayman'
CONFIRM_RU = '✅ Подтверждаю'


def _lang(employee): return getattr(employee, 'language', None) or 'uz'
def _confirm_text(lang='uz'): return CONFIRM_RU if lang == 'ru' else CONFIRM_UZ

def _is_cancel(text, lang='uz'):
    t = (text or '').strip().lower()
    return t in ['❌ bekor qilish','bekor qilish','cancel','❌ отменить','отменить']

def _lines(options): return '\n'.join([f"{i}. {x['title']}" for i,x in enumerate(options, start=1)])
def _titles(options): return [f"{i}. {x['title']}" for i,x in enumerate(options, start=1)]
def _pick(text, options):
    raw=(text or '').strip()
    if raw.split('.',1)[0].isdigit():
        i=int(raw.split('.',1)[0])-1
        if 0<=i<len(options): return options[i]
    low=raw.lower()
    for idx,item in enumerate(options, start=1):
        if low in [item['title'].lower(), f"{idx}. {item['title']}".lower()]: return item
    return None

async def _employee_or_error(message: Message):
    employee, account = await get_employee_context(message.from_user.id)
    if not employee or not account or not account.is_allowed or not employee.can_use_bot or employee.status != 'active':
        await message.answer('⛔ Ruxsat yo‘q. /start ni bosing yoki admin bilan bog‘laning.')
        return None, None
    return employee, account

async def _main_menu(message, employee):
    buttons = await get_active_buttons(employee.role_id)
    await message.answer('Bosh menyu.', reply_markup=main_menu_keyboard(buttons, _lang(employee)))

async def start_money_flow(message: Message, state: FSMContext, employee, account, money_type: str):
    lang = _lang(employee)
    partners = await list_partners('customer' if money_type == 'money_in' else 'supplier')
    await state.clear()
    await state.update_data(employee_id=employee.id, telegram_id=account.telegram_id, lang=lang, money_type=money_type, partner_options=partners)
    if partners:
        await state.set_state(MoneyFlow.partner)
        await message.answer(('Kimdan pul oldingiz?' if money_type=='money_in' else 'Kimga pul berdingiz?') + '\n' + _lines(partners), reply_markup=choice_keyboard(_titles(partners), lang))
    else:
        await state.set_state(MoneyFlow.amount)
        await message.answer('Hamkorlar ro‘yxati bo‘sh. Summani kiriting:', reply_markup=cancel_keyboard(lang))

@router.message(MoneyFlow.partner)
async def money_partner(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    if not employee: return
    if _is_cancel(message.text, _lang(employee)): await state.clear(); await _main_menu(message, employee); return
    data=await state.get_data(); picked=_pick(message.text, data.get('partner_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan tanlang.'); return
    await state.update_data(partner_id=picked['id'], partner_title=picked['title'])
    await state.set_state(MoneyFlow.amount)
    await message.answer('Summa kiriting:', reply_markup=cancel_keyboard(_lang(employee)))

@router.message(MoneyFlow.amount)
async def money_amount(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    if not employee: return
    try: amount=parse_decimal(message.text)
    except Exception as exc: await message.answer(str(exc)); return
    await state.update_data(amount=amount)
    await state.set_state(MoneyFlow.currency)
    await message.answer('Valyutani tanlang:', reply_markup=choice_keyboard(['UZS','USD'], _lang(employee)))

@router.message(MoneyFlow.currency)
async def money_currency(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    cur=(message.text or '').strip().upper()
    if cur not in ['UZS','USD']:
        await message.answer('UZS yoki USD tanlang.'); return
    await state.update_data(currency=cur)
    await state.set_state(MoneyFlow.method)
    await message.answer('To‘lov usuli:', reply_markup=choice_keyboard(['cash','bank','card','other'], _lang(employee)))

@router.message(MoneyFlow.method)
async def money_method(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    method=(message.text or '').strip().lower()
    if method not in ['cash','bank','card','other']:
        await message.answer('cash/bank/card/other tanlang.'); return
    await state.update_data(method=method)
    await state.set_state(MoneyFlow.description)
    await message.answer('Nima uchun? Qisqa sabab yozing:', reply_markup=cancel_keyboard(_lang(employee)))

@router.message(MoneyFlow.description)
async def money_description(message: Message, state: FSMContext):
    await state.update_data(description=(message.text or '').strip())
    await state.set_state(MoneyFlow.comment)
    await message.answer('Izoh yozing yoki “-” yuboring:')

@router.message(MoneyFlow.comment)
async def money_comment(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    data=await state.get_data()
    comment='' if (message.text or '').strip()=='-' else (message.text or '').strip()
    await state.update_data(comment=comment)
    data=await state.get_data()
    preview=(f"Pul operatsiyasi — tekshirib oling:\nHamkor: {data.get('partner_title','—')}\nSumma: {data['amount']} {data['currency']}\nUsul: {data['method']}\nSabab: {data.get('description','—')}\n\nTasdiqlaysizmi?")
    await state.set_state(MoneyFlow.confirm)
    await message.answer(preview, reply_markup=choice_keyboard([_confirm_text(_lang(employee)), '❌ Bekor qilish'], _lang(employee)))

@router.message(MoneyFlow.confirm)
async def money_confirm(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    if (message.text or '').strip() != _confirm_text(_lang(employee)):
        await state.clear(); await _main_menu(message, employee); return
    data=await state.get_data()
    result=await create_money_from_bot(data)
    await state.clear()
    extra='\n⚠️ Katta summa: webda hujjat biriktirish majburiy.' if result.get('high_value') else ''
    await message.answer(f"✅ Pul operatsiyasi yuborildi: {result['number']}\nStatus: tasdiq kutilmoqda.{extra}")
    await _main_menu(message, employee)

async def start_sale_flow(message: Message, state: FSMContext, employee, account, debt_mode=False):
    lang=_lang(employee); products=await list_products(lang)
    await state.clear(); await state.update_data(employee_id=employee.id, telegram_id=account.telegram_id, lang=lang, debt_mode=debt_mode, product_options=products)
    if not products:
        await message.answer('Mahsulot katalogi bo‘sh.'); return
    await state.set_state(SaleFlow.product)
    await message.answer(('Nima sotildi?' if lang=='uz' else 'Что продано?')+'\n'+_lines(products), reply_markup=choice_keyboard(_titles(products), lang))

@router.message(SaleFlow.product)
async def sale_product(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    data=await state.get_data(); picked=_pick(message.text, data.get('product_options', []))
    if not picked: await message.answer('Ro‘yxatdan tanlang.'); return
    warehouses=await list_warehouses()
    await state.update_data(product_id=picked['id'], product_title=picked['title'], warehouse_options=warehouses)
    await state.set_state(SaleFlow.warehouse)
    await message.answer('Qayerdan sotildi?\n'+_lines(warehouses), reply_markup=choice_keyboard(_titles(warehouses), _lang(employee)))

@router.message(SaleFlow.warehouse)
async def sale_warehouse(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    data=await state.get_data(); picked=_pick(message.text, data.get('warehouse_options', []))
    if not picked: await message.answer('Ro‘yxatdan tanlang.'); return
    await state.update_data(warehouse_id=picked['id'], warehouse_title=picked['title'])
    await state.set_state(SaleFlow.quantity)
    await message.answer('Miqdor kiriting:', reply_markup=cancel_keyboard(_lang(employee)))

@router.message(SaleFlow.quantity)
async def sale_quantity(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    try: qty=parse_decimal(message.text)
    except Exception as exc: await message.answer(str(exc)); return
    units=await list_units()
    await state.update_data(quantity=qty, unit_options=units)
    await state.set_state(SaleFlow.unit)
    await message.answer('Birlik tanlang:\n'+_lines(units), reply_markup=choice_keyboard(_titles(units), _lang(employee)))

@router.message(SaleFlow.unit)
async def sale_unit(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    data=await state.get_data(); picked=_pick(message.text, data.get('unit_options', []))
    if not picked: await message.answer('Ro‘yxatdan tanlang.'); return
    await state.update_data(unit_id=picked['id'], unit_title=picked['title'])
    await state.set_state(SaleFlow.price)
    await message.answer('Birlik narxini kiriting:')

@router.message(SaleFlow.price)
async def sale_price(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    try: price=parse_decimal(message.text)
    except Exception as exc: await message.answer(str(exc)); return
    partners=await list_partners('customer')
    await state.update_data(price_per_unit=price, customer_options=partners)
    await state.set_state(SaleFlow.customer)
    await message.answer('Mijozni tanlang:\n'+_lines(partners), reply_markup=choice_keyboard(_titles(partners), _lang(employee)))

@router.message(SaleFlow.customer)
async def sale_customer(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    data=await state.get_data(); picked=_pick(message.text, data.get('customer_options', []))
    if not picked: await message.answer('Ro‘yxatdan tanlang.'); return
    await state.update_data(customer_id=picked['id'], customer_title=picked['title'])
    await state.set_state(SaleFlow.payment_type)
    default='debt' if data.get('debt_mode') else 'cash'
    await message.answer(f'To‘lov turi tanlang. Tavsiya: {default}', reply_markup=choice_keyboard(['cash','partial','debt','mixed'], _lang(employee)))

@router.message(SaleFlow.payment_type)
async def sale_payment_type(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    pt=(message.text or '').strip().lower()
    if pt not in ['cash','partial','debt','mixed']:
        await message.answer('cash/partial/debt/mixed tanlang.'); return
    await state.update_data(payment_type=pt, currency='UZS', method='cash')
    if pt in ['partial','mixed']:
        await state.set_state(SaleFlow.paid_amount); await message.answer('Hozir olingan pul summasini kiriting:'); return
    if pt == 'cash':
        data=await state.get_data(); await state.update_data(paid_amount=data['quantity']*data['price_per_unit'])
        await state.set_state(SaleFlow.comment); await message.answer('Izoh yozing yoki “-” yuboring:'); return
    await state.update_data(paid_amount=Decimal('0'))
    await state.set_state(SaleFlow.due_date); await message.answer('Qarz muddati sanasini kiriting: 25.05.2026 yoki “-”')

@router.message(SaleFlow.paid_amount)
async def sale_paid(message: Message, state: FSMContext):
    try: paid=parse_decimal(message.text)
    except Exception as exc: await message.answer(str(exc)); return
    await state.update_data(paid_amount=paid)
    await state.set_state(SaleFlow.due_date)
    await message.answer('Qarz muddati sanasini kiriting: 25.05.2026 yoki “-”')

@router.message(SaleFlow.due_date)
async def sale_due(message: Message, state: FSMContext):
    try: due=parse_date(message.text)
    except Exception as exc: await message.answer(str(exc)); return
    await state.update_data(due_date=due)
    await state.set_state(SaleFlow.comment)
    await message.answer('Izoh yozing yoki “-” yuboring:')

@router.message(SaleFlow.comment)
async def sale_comment(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    comment='' if (message.text or '').strip()=='-' else (message.text or '').strip()
    await state.update_data(comment=comment)
    data=await state.get_data()
    total=data['quantity']*data['price_per_unit']; debt=total-data.get('paid_amount', Decimal('0'))
    text=f"Savdo — tekshirib oling:\nMahsulot: {data['product_title']}\nJoy: {data['warehouse_title']}\nMiqdor: {data['quantity']} {data['unit_title']}\nNarx: {data['price_per_unit']}\nJami: {total} UZS\nOlingan: {data.get('paid_amount',0)}\nQarz: {debt}\nMijoz: {data['customer_title']}\n\nTasdiqlaysizmi?"
    await state.set_state(SaleFlow.confirm)
    await message.answer(text, reply_markup=choice_keyboard([_confirm_text(_lang(employee)), '❌ Bekor qilish'], _lang(employee)))

@router.message(SaleFlow.confirm)
async def sale_confirm(message: Message, state: FSMContext):
    employee,_=await _employee_or_error(message)
    if (message.text or '').strip()!=_confirm_text(_lang(employee)):
        await state.clear(); await _main_menu(message, employee); return
    data=await state.get_data()
    result=await create_sale_from_bot(data)
    await state.clear()
    extra='\n⚠️ Katta summa: webda hujjat biriktirish majburiy.' if result.get('high_value') else ''
    await message.answer(f"✅ Savdo yuborildi: {result['number']}\nJami: {result['total']}\nQarz: {result['debt']}\nStatus: tasdiq kutilmoqda.{extra}")
    await _main_menu(message, employee)

async def show_debts(message: Message, debt_type='they_owe'):
    text = await debts_summary_text(debt_type)
    await message.answer(text)
