from __future__ import annotations

from decimal import Decimal

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardRemove

from keyboards.choice_keyboards import cancel_keyboard, cancel_text, choice_keyboard, skip_text
from keyboards.main_menu import main_menu_keyboard
from services.employee_service import get_active_buttons, get_employee_context
from services.stock_service import (
    create_stock_entry_from_bot,
    create_stock_output_from_bot,
    get_balances_text,
    get_my_today_reports,
    get_preview_entry,
    get_preview_output,
    list_products,
    list_units,
    list_warehouses,
    money_decimal,
    output_type_options,
    parse_decimal,
)
from states.stock_states import StockEntryFlow, StockOutputFlow

router = Router()

CONFIRM_UZ = '✅ Tasdiqlayman'
CONFIRM_RU = '✅ Подтверждаю'

PAYMENT_OPTIONS = [
    {'id': 'cash', 'uz': 'Naqd', 'ru': 'Наличные'},
    {'id': 'bank', 'uz': 'Bank', 'ru': 'Банк'},
    {'id': 'partial', 'uz': 'Qisman', 'ru': 'Частично'},
    {'id': 'debt', 'uz': 'Nasiya', 'ru': 'В долг'},
    {'id': 'mixed', 'uz': 'Aralash', 'ru': 'Смешанный'},
]


def _lang(employee):
    return getattr(employee, 'language', None) or 'uz'


def _confirm_text(lang='uz'):
    return CONFIRM_RU if lang == 'ru' else CONFIRM_UZ


def _is_cancel(text: str, lang='uz') -> bool:
    t = (text or '').strip().lower()
    return t in ['❌ bekor qilish', 'bekor qilish', 'cancel', '❌ отменить', 'отменить', 'отмена']


def _is_skip(text: str) -> bool:
    t = (text or '').strip().lower()
    return t in [
        '⏭ o‘tkazib yuborish', '⏭ o\'tkazib yuborish', '⏭ otkazib yuborish',
        'o‘tkazib yuborish', "o'tkazib yuborish", 'otkazib yuborish', '-', 'yoq', "yo'q", 'йук',
        '⏭ пропустить', 'пропустить', 'нет', 'skip',
    ]


def _option_lines(options: list[dict], lang='uz') -> str:
    return '\n'.join([f"{i}. {item['title']}" for i, item in enumerate(options, start=1)])


def _option_titles(options: list[dict]) -> list[str]:
    return [f"{i}. {item['title']}" for i, item in enumerate(options, start=1)]


def _pick_option(text: str, options: list[dict]) -> dict | None:
    raw = (text or '').strip()
    if raw.split('.', 1)[0].isdigit():
        idx = int(raw.split('.', 1)[0]) - 1
        if 0 <= idx < len(options):
            return options[idx]
    lowered = raw.lower()
    for item in options:
        if lowered == item['title'].lower():
            return item
        if lowered == f"{options.index(item)+1}. {item['title']}".lower():
            return item
    return None


async def _employee_or_error(message: Message):
    employee, account = await get_employee_context(message.from_user.id)
    if not employee or not account or not account.is_allowed or not employee.can_use_bot or employee.status != 'active':
        await message.answer('⛔ Ruxsat yo‘q. /start ni bosing yoki admin bilan bog‘laning.')
        return None, None
    return employee, account


async def _send_main_menu(message: Message, employee):
    lang = _lang(employee)
    buttons = await get_active_buttons(employee.role_id)
    await message.answer(
        'Bosh menyu.' if lang == 'uz' else 'Главное меню.',
        reply_markup=main_menu_keyboard(buttons, lang),
    )


async def cancel_current_flow(message: Message, state: FSMContext, employee=None):
    if not employee:
        employee, _ = await _employee_or_error(message)
    await state.clear()
    if employee:
        await _send_main_menu(message, employee)
    else:
        await message.answer('Bekor qilindi.', reply_markup=ReplyKeyboardRemove())



async def start_stock_entry(message: Message, state: FSMContext, employee, account):
    lang = _lang(employee)
    products = await list_products(lang)
    if not products:
        await message.answer('Mahsulot katalogi bo‘sh. Avval web panelda mahsulot qo‘shing.' if lang == 'uz' else 'Каталог товаров пуст.')
        return
    await state.clear()
    await state.update_data(employee_id=employee.id, telegram_id=account.telegram_id, lang=lang, product_options=products)
    await state.set_state(StockEntryFlow.product)
    await message.answer(
        ('🌾 <b>Xomashyo kirim</b>\nQaysi mahsulot keldi?\n' if lang == 'uz' else '🌾 <b>Приход сырья</b>\nКакой товар поступил?\n') + _option_lines(products, lang),
        parse_mode='HTML',
        reply_markup=choice_keyboard(_option_titles(products), lang),
    )


@router.message(StockEntryFlow.product)
async def entry_product(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    data = await state.get_data()
    picked = _pick_option(message.text, data.get('product_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan raqam tanlang.' if lang == 'uz' else 'Выберите номер из списка.'); return
    warehouses = await list_warehouses(lang)
    if not warehouses:
        await message.answer('Omborlar ro‘yxati bo‘sh. Avval web panelda ombor qo‘shing.' if lang == 'uz' else 'Список складов пуст.'); return
    await state.update_data(product_id=picked['id'], product_title=picked['title'], warehouse_options=warehouses)
    await state.set_state(StockEntryFlow.warehouse)
    await message.answer(
        ('Qaysi omborga tushdi?\n' if lang == 'uz' else 'На какой склад поступило?\n') + _option_lines(warehouses, lang),
        reply_markup=choice_keyboard(_option_titles(warehouses), lang),
    )


@router.message(StockEntryFlow.warehouse)
async def entry_warehouse(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    data = await state.get_data()
    picked = _pick_option(message.text, data.get('warehouse_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan raqam tanlang.' if lang == 'uz' else 'Выберите номер из списка.'); return
    await state.update_data(warehouse_id=picked['id'], warehouse_title=picked['title'])
    await state.set_state(StockEntryFlow.quantity)
    await message.answer('Miqdor kiriting. Masalan: 10000' if lang == 'uz' else 'Введите количество. Например: 10000', reply_markup=cancel_keyboard(lang))


@router.message(StockEntryFlow.quantity)
async def entry_quantity(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    try:
        qty = parse_decimal(message.text)
    except ValueError as e:
        await message.answer(f'❌ {e}. Qayta kiriting.' if lang == 'uz' else f'❌ {e}. Введите заново.'); return
    units = await list_units(lang)
    await state.update_data(quantity=str(qty), unit_options=units)
    await state.set_state(StockEntryFlow.unit)
    await message.answer(('Birlik tanlang:\n' if lang == 'uz' else 'Выберите единицу:\n') + _option_lines(units, lang), reply_markup=choice_keyboard(_option_titles(units), lang))


@router.message(StockEntryFlow.unit)
async def entry_unit(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    data = await state.get_data()
    picked = _pick_option(message.text, data.get('unit_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan raqam tanlang.' if lang == 'uz' else 'Выберите номер из списка.'); return
    await state.update_data(unit_id=picked['id'], unit_title=picked['title'])
    await state.set_state(StockEntryFlow.price)
    await message.answer('Birlik narxini kiriting. Masalan: 3800' if lang == 'uz' else 'Введите цену за единицу. Например: 3800', reply_markup=cancel_keyboard(lang))


@router.message(StockEntryFlow.price)
async def entry_price(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    try:
        price = money_decimal(message.text)
    except ValueError as e:
        await message.answer(f'❌ {e}. Qayta kiriting.' if lang == 'uz' else f'❌ {e}. Введите заново.'); return
    await state.update_data(price_per_unit=str(price), currency='UZS')
    await state.set_state(StockEntryFlow.supplier)
    await message.answer('Yetkazib beruvchi nomini kiriting.' if lang == 'uz' else 'Введите поставщика.', reply_markup=cancel_keyboard(lang))


@router.message(StockEntryFlow.supplier)
async def entry_supplier(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    supplier = (message.text or '').strip()
    if len(supplier) < 2:
        await message.answer('Yetkazib beruvchi nomini to‘liqroq kiriting.' if lang == 'uz' else 'Введите поставщика подробнее.'); return
    options = [{'id': o['id'], 'title': o['ru'] if lang == 'ru' else o['uz']} for o in PAYMENT_OPTIONS]
    await state.update_data(supplier_name=supplier, payment_options=options)
    await state.set_state(StockEntryFlow.payment_type)
    await message.answer(('To‘lov turini tanlang:\n' if lang == 'uz' else 'Выберите тип оплаты:\n') + _option_lines(options, lang), reply_markup=choice_keyboard(_option_titles(options), lang))


@router.message(StockEntryFlow.payment_type)
async def entry_payment_type(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    data = await state.get_data()
    picked = _pick_option(message.text, data.get('payment_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan raqam tanlang.' if lang == 'uz' else 'Выберите номер из списка.'); return
    await state.update_data(payment_type=picked['id'])
    if picked['id'] in ['partial', 'mixed']:
        await state.set_state(StockEntryFlow.paid_amount)
        await message.answer('Hozir qancha to‘landi?' if lang == 'uz' else 'Сколько оплачено сейчас?', reply_markup=cancel_keyboard(lang))
    else:
        await state.update_data(paid_amount='0')
        await state.set_state(StockEntryFlow.vehicle_number)
        await message.answer('Mashina raqamini kiriting yoki o‘tkazib yuboring.' if lang == 'uz' else 'Введите номер машины или пропустите.', reply_markup=cancel_keyboard(lang, include_skip=True))


@router.message(StockEntryFlow.paid_amount)
async def entry_paid(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    try:
        paid = money_decimal(message.text)
    except ValueError as e:
        await message.answer(f'❌ {e}. Qayta kiriting.' if lang == 'uz' else f'❌ {e}. Введите заново.'); return
    await state.update_data(paid_amount=str(paid))
    await state.set_state(StockEntryFlow.vehicle_number)
    await message.answer('Mashina raqamini kiriting yoki o‘tkazib yuboring.' if lang == 'uz' else 'Введите номер машины или пропустите.', reply_markup=cancel_keyboard(lang, include_skip=True))


@router.message(StockEntryFlow.vehicle_number)
async def entry_vehicle(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    await state.update_data(vehicle_number='' if _is_skip(message.text) else (message.text or '').strip())
    await state.set_state(StockEntryFlow.driver_name)
    await message.answer('Haydovchi ismini kiriting yoki o‘tkazib yuboring.' if lang == 'uz' else 'Введите имя водителя или пропустите.', reply_markup=cancel_keyboard(lang, include_skip=True))


@router.message(StockEntryFlow.driver_name)
async def entry_driver(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    await state.update_data(driver_name='' if _is_skip(message.text) else (message.text or '').strip())
    data = await state.get_data()
    preview = await get_preview_entry(data)
    await state.update_data(is_high_value=preview['is_high_value'])
    await state.set_state(StockEntryFlow.document_number)
    if preview['is_high_value']:
        await message.answer('⚠️ Katta summa. Hujjat/nakladnoy raqami majburiy.' if lang == 'uz' else '⚠️ Крупная сумма. Номер документа обязателен.', reply_markup=cancel_keyboard(lang))
    else:
        await message.answer('Hujjat/nakladnoy raqamini kiriting yoki o‘tkazib yuboring.' if lang == 'uz' else 'Введите номер документа или пропустите.', reply_markup=cancel_keyboard(lang, include_skip=True))


@router.message(StockEntryFlow.document_number)
async def entry_document(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    data = await state.get_data()
    doc = '' if _is_skip(message.text) else (message.text or '').strip()
    if data.get('is_high_value') and not doc:
        await message.answer('Katta summa uchun hujjat raqami majburiy.' if lang == 'uz' else 'Для крупной суммы номер документа обязателен.'); return
    await state.update_data(document_number=doc)
    await state.set_state(StockEntryFlow.comment)
    if data.get('is_high_value'):
        await message.answer('Katta summa uchun izoh majburiy. Izoh kiriting.' if lang == 'uz' else 'Для крупной суммы комментарий обязателен.', reply_markup=cancel_keyboard(lang))
    else:
        await message.answer('Izoh kiriting yoki o‘tkazib yuboring.' if lang == 'uz' else 'Введите комментарий или пропустите.', reply_markup=cancel_keyboard(lang, include_skip=True))


@router.message(StockEntryFlow.comment)
async def entry_comment(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    data = await state.get_data()
    comment = '' if _is_skip(message.text) else (message.text or '').strip()
    if data.get('is_high_value') and len(comment) < 3:
        await message.answer('Katta summa uchun izoh majburiy.' if lang == 'uz' else 'Для крупной суммы комментарий обязателен.'); return
    await state.update_data(comment=comment)
    data = await state.get_data()
    preview = await get_preview_entry(data)
    await state.set_state(StockEntryFlow.confirm)
    warning = '\n⚠️ <b>KATTA SUMMA:</b> hujjat va rahbar tasdig‘i majburiy.' if preview['is_high_value'] and lang == 'uz' else ('\n⚠️ <b>КРУПНАЯ СУММА:</b> документ и подтверждение руководителя обязательны.' if preview['is_high_value'] else '')
    text = (
        f"🌾 <b>Kirimni tekshiring</b>\n"
        f"Mahsulot: <b>{preview['product']}</b>\n"
        f"Ombor: {preview['warehouse']}\n"
        f"Miqdor: {preview['quantity']} {preview['unit']} ({preview['base_quantity']} {preview['base_unit']})\n"
        f"Narx: {preview['price_per_unit']} {preview['currency']}\n"
        f"Jami: <b>{preview['total_amount']} {preview['currency']}</b>\n"
        f"To‘landi: {preview['paid_amount']}\n"
        f"Qarz: {preview['debt_amount']}\n"
        f"Status: Tasdiq kutilmoqda{warning}\n\nTasdiqlaysizmi?"
        if lang == 'uz' else
        f"🌾 <b>Проверьте приход</b>\n"
        f"Товар: <b>{preview['product']}</b>\n"
        f"Склад: {preview['warehouse']}\n"
        f"Кол-во: {preview['quantity']} {preview['unit']} ({preview['base_quantity']} {preview['base_unit']})\n"
        f"Цена: {preview['price_per_unit']} {preview['currency']}\n"
        f"Итого: <b>{preview['total_amount']} {preview['currency']}</b>\n"
        f"Оплачено: {preview['paid_amount']}\n"
        f"Долг: {preview['debt_amount']}\n"
        f"Статус: ожидает подтверждения{warning}\n\nПодтверждаете?"
    )
    await message.answer(text, parse_mode='HTML', reply_markup=choice_keyboard([_confirm_text(lang)], lang))


@router.message(StockEntryFlow.confirm)
async def entry_confirm(message: Message, state: FSMContext):
    employee, account = await _employee_or_error(message)
    if not employee:
        return
    lang = _lang(employee)
    if _is_cancel(message.text, lang):
        await cancel_current_flow(message, state, employee); return
    if (message.text or '').strip() != _confirm_text(lang):
        await message.answer('Tasdiqlash yoki bekor qilishni tanlang.' if lang == 'uz' else 'Выберите подтверждение или отмену.'); return
    data = await state.get_data()
    try:
        entry = await create_stock_entry_from_bot(data, employee.id, account.telegram_id)
    except Exception as e:
        await message.answer(f'❌ Saqlashda xato: {e}' if lang == 'uz' else f'❌ Ошибка сохранения: {e}')
        return
    await state.clear()
    await message.answer(
        f"✅ Kirim yuborildi. Raqam: <b>{entry.entry_number}</b>\nStatus: Tasdiq kutilmoqda.\nOmbor qoldig‘i boshliq/admin tasdiqlagandan keyin oshadi."
        if lang == 'uz' else
        f"✅ Приход отправлен. Номер: <b>{entry.entry_number}</b>\nСтатус: ожидает подтверждения.",
        parse_mode='HTML',
    )
    await _send_main_menu(message, employee)


async def start_stock_output(message: Message, state: FSMContext, employee, account):
    lang = _lang(employee)
    products = await list_products(lang)
    if not products:
        await message.answer('Mahsulot katalogi bo‘sh.' if lang == 'uz' else 'Каталог пуст.'); return
    await state.clear()
    await state.update_data(employee_id=employee.id, telegram_id=account.telegram_id, lang=lang, product_options=products)
    await state.set_state(StockOutputFlow.product)
    await message.answer(('📦 <b>Xomashyo chiqim</b>\nQaysi mahsulot chiqadi?\n' if lang == 'uz' else '📦 <b>Расход сырья</b>\nКакой товар списывается?\n') + _option_lines(products, lang), parse_mode='HTML', reply_markup=choice_keyboard(_option_titles(products), lang))


@router.message(StockOutputFlow.product)
async def output_product(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    data = await state.get_data(); picked = _pick_option(message.text, data.get('product_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan raqam tanlang.' if lang == 'uz' else 'Выберите номер из списка.'); return
    warehouses = await list_warehouses(lang)
    await state.update_data(product_id=picked['id'], product_title=picked['title'], warehouse_options=warehouses)
    await state.set_state(StockOutputFlow.warehouse)
    await message.answer(('Qaysi ombordan chiqadi?\n' if lang == 'uz' else 'С какого склада?\n') + _option_lines(warehouses, lang), reply_markup=choice_keyboard(_option_titles(warehouses), lang))


@router.message(StockOutputFlow.warehouse)
async def output_warehouse(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    data = await state.get_data(); picked = _pick_option(message.text, data.get('warehouse_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan raqam tanlang.' if lang == 'uz' else 'Выберите номер из списка.'); return
    await state.update_data(warehouse_id=picked['id'], warehouse_title=picked['title'])
    await state.set_state(StockOutputFlow.quantity)
    await message.answer('Miqdor kiriting.' if lang == 'uz' else 'Введите количество.', reply_markup=cancel_keyboard(lang))


@router.message(StockOutputFlow.quantity)
async def output_quantity(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    try:
        qty = parse_decimal(message.text)
    except ValueError as e:
        await message.answer(f'❌ {e}. Qayta kiriting.' if lang == 'uz' else f'❌ {e}. Введите заново.'); return
    units = await list_units(lang)
    await state.update_data(quantity=str(qty), unit_options=units)
    await state.set_state(StockOutputFlow.unit)
    await message.answer(('Birlik tanlang:\n' if lang == 'uz' else 'Выберите единицу:\n') + _option_lines(units, lang), reply_markup=choice_keyboard(_option_titles(units), lang))


@router.message(StockOutputFlow.unit)
async def output_unit(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    data = await state.get_data(); picked = _pick_option(message.text, data.get('unit_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan raqam tanlang.' if lang == 'uz' else 'Выберите номер из списка.'); return
    options = output_type_options(lang)
    await state.update_data(unit_id=picked['id'], unit_title=picked['title'], output_type_options=options)
    await state.set_state(StockOutputFlow.output_type)
    await message.answer(('Chiqim turini tanlang:\n' if lang == 'uz' else 'Выберите тип расхода:\n') + _option_lines(options, lang), reply_markup=choice_keyboard(_option_titles(options), lang))


@router.message(StockOutputFlow.output_type)
async def output_type(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    data = await state.get_data(); picked = _pick_option(message.text, data.get('output_type_options', []))
    if not picked:
        await message.answer('Ro‘yxatdan raqam tanlang.' if lang == 'uz' else 'Выберите номер из списка.'); return
    await state.update_data(output_type=picked['id'], output_type_title=picked['title'])
    await state.set_state(StockOutputFlow.receiver)
    await message.answer('Kimga berildi? Masalan: Ishlab chiqarish liniyasi / xodim / mijoz.' if lang == 'uz' else 'Кому выдано?', reply_markup=cancel_keyboard(lang))


@router.message(StockOutputFlow.receiver)
async def output_receiver(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    await state.update_data(receiver_name=(message.text or '').strip())
    await state.set_state(StockOutputFlow.purpose)
    await message.answer('Maqsadni yozing. Masalan: ishlab chiqarish, savdo, transfer.' if lang == 'uz' else 'Укажите цель.', reply_markup=cancel_keyboard(lang))


@router.message(StockOutputFlow.purpose)
async def output_purpose(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    await state.update_data(purpose=(message.text or '').strip())
    await state.set_state(StockOutputFlow.comment)
    await message.answer('Izoh kiriting yoki o‘tkazib yuboring.' if lang == 'uz' else 'Введите комментарий или пропустите.', reply_markup=cancel_keyboard(lang, include_skip=True))


@router.message(StockOutputFlow.comment)
async def output_comment(message: Message, state: FSMContext):
    employee, _ = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    await state.update_data(comment='' if _is_skip(message.text) else (message.text or '').strip())
    data = await state.get_data()
    try:
        preview = await get_preview_output(data)
    except Exception as e:
        await message.answer(f'❌ Tekshiruv xatosi: {e}' if lang == 'uz' else f'❌ Ошибка проверки: {e}'); return
    if not preview['has_enough']:
        await message.answer(
            f"❌ Omborda yetarli qoldiq yo‘q. Hozirgi qoldiq: {preview['current_balance']} {preview['base_unit']}"
            if lang == 'uz' else
            f"❌ Недостаточно остатка. Сейчас: {preview['current_balance']} {preview['base_unit']}",
            reply_markup=cancel_keyboard(lang),
        )
        return
    await state.set_state(StockOutputFlow.confirm)
    text = (
        f"📦 <b>Chiqimni tekshiring</b>\n"
        f"Mahsulot: <b>{preview['product']}</b>\n"
        f"Ombor: {preview['warehouse']}\n"
        f"Miqdor: {preview['quantity']} {preview['unit']} ({preview['base_quantity']} {preview['base_unit']})\n"
        f"Hozirgi qoldiq: {preview['current_balance']} {preview['base_unit']}\n"
        f"Tur: {data.get('output_type_title')}\n"
        f"Status: Tasdiq kutilmoqda\n\nTasdiqlaysizmi?"
        if lang == 'uz' else
        f"📦 <b>Проверьте расход</b>\n"
        f"Товар: <b>{preview['product']}</b>\n"
        f"Склад: {preview['warehouse']}\n"
        f"Кол-во: {preview['quantity']} {preview['unit']} ({preview['base_quantity']} {preview['base_unit']})\n"
        f"Остаток: {preview['current_balance']} {preview['base_unit']}\n"
        f"Тип: {data.get('output_type_title')}\n"
        f"Статус: ожидает подтверждения\n\nПодтверждаете?"
    )
    await message.answer(text, parse_mode='HTML', reply_markup=choice_keyboard([_confirm_text(lang)], lang))


@router.message(StockOutputFlow.confirm)
async def output_confirm(message: Message, state: FSMContext):
    employee, account = await _employee_or_error(message)
    if not employee: return
    lang = _lang(employee)
    if _is_cancel(message.text, lang): await cancel_current_flow(message, state, employee); return
    if (message.text or '').strip() != _confirm_text(lang):
        await message.answer('Tasdiqlash yoki bekor qilishni tanlang.' if lang == 'uz' else 'Выберите подтверждение или отмену.'); return
    data = await state.get_data()
    try:
        output = await create_stock_output_from_bot(data, employee.id, account.telegram_id)
    except Exception as e:
        await message.answer(f'❌ Saqlashda xato: {e}' if lang == 'uz' else f'❌ Ошибка сохранения: {e}'); return
    await state.clear()
    await message.answer(
        f"✅ Chiqim yuborildi. Raqam: <b>{output.output_number}</b>\nStatus: Tasdiq kutilmoqda.\nOmbor qoldig‘i boshliq/admin tasdiqlagandan keyin kamayadi."
        if lang == 'uz' else
        f"✅ Расход отправлен. Номер: <b>{output.output_number}</b>\nСтатус: ожидает подтверждения.",
        parse_mode='HTML',
    )
    await _send_main_menu(message, employee)


async def show_warehouse_balance(message: Message, employee):
    lang = _lang(employee)
    text = await get_balances_text(lang)
    await message.answer(text, parse_mode='HTML')


async def show_my_reports(message: Message, employee):
    lang = _lang(employee)
    text = await get_my_today_reports(employee.id, lang)
    await message.answer(text, parse_mode='HTML')
