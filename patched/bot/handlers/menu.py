from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from services.employee_service import audit_bot_action, get_active_buttons, get_employee_context
from keyboards.main_menu import button_title, main_menu_keyboard
from handlers.stock_forms import start_stock_entry, start_stock_output, show_my_reports, show_warehouse_balance
from handlers.finance_sales_forms import start_money_flow, start_sale_flow, show_debts
from services.phase7_service import approval_summary_text, correction_summary_text

router = Router()

async def _resolve_employee(message: Message):
    employee, account = await get_employee_context(message.from_user.id)
    if not employee or not account or not account.is_allowed or not employee.can_use_bot or employee.status != 'active':
        await message.answer('⛔ Ruxsat yo‘q. /start ni bosing yoki admin bilan bog‘laning.')
        return None, None
    return employee, account

@router.message()
async def menu_handler(message: Message, state: FSMContext):
    employee, account = await _resolve_employee(message)
    if not employee:
        return
    lang = employee.language or 'uz'
    buttons = await get_active_buttons(employee.role_id)
    allowed_titles = {button_title(b, lang): b for b in buttons}
    text = (message.text or '').strip()

    if text not in allowed_titles:
        await audit_bot_action(employee.id, account.telegram_id, 'telegram_unknown_button', note=text[:200])
        await message.answer(
            'Bu button sizga ruxsat berilmagan yoki topilmadi. /start ni qayta bosing.' if lang == 'uz' else
            'Эта кнопка не разрешена или не найдена. Нажмите /start ещё раз.',
            reply_markup=main_menu_keyboard(buttons, lang),
        )
        return

    code = allowed_titles[text]['code']
    await audit_bot_action(employee.id, account.telegram_id, f'telegram_button_{code}', note=text)

    if code == 'profile':
        await message.answer(
            f"👤 <b>{employee.full_name}</b>\n"
            f"Lavozim: {employee.position or '—'}\n"
            f"Rol: {employee.role.name_uz if employee.role else '—'}\n"
            f"Telegram ID: <code>{account.telegram_id}</code>\n"
            f"Til: {employee.language}",
            parse_mode='HTML',
        )
        return

    if code == 'stock_entry':
        await start_stock_entry(message, state, employee, account); return
    if code == 'stock_output':
        await start_stock_output(message, state, employee, account); return
    if code == 'warehouse_balance':
        await show_warehouse_balance(message, employee); return
    if code == 'my_reports':
        await show_my_reports(message, employee); return
    if code == 'money_in':
        await start_money_flow(message, state, employee, account, 'money_in'); return
    if code == 'money_out':
        await start_money_flow(message, state, employee, account, 'money_out'); return
    if code == 'sale':
        await start_sale_flow(message, state, employee, account, debt_mode=False); return
    if code == 'debt_sale':
        await start_sale_flow(message, state, employee, account, debt_mode=True); return
    if code == 'they_owe':
        await show_debts(message, 'they_owe'); return
    if code == 'we_owe':
        await show_debts(message, 'we_owe'); return
    if code in ['approvals', 'pending_approvals']:
        await message.answer(await approval_summary_text()); return
    if code == 'correction_request':
        await message.answer(await correction_summary_text()); return
    if code in ['debts', 'finance_report', 'debt_payment']:
        await message.answer('Bu bo‘limning to‘liq nazorati web panelda. Qisqa ro‘yxat uchun “Bizga qarzlar” yoki “Bizning qarzimiz” buttonidan foydalaning.'); return
    if code == 'help':
        await message.answer('Yordam: barcha muhim operatsiyalar avval tasdiq kutadi. Xato bo‘lsa tuzatish so‘rovi orqali yuradi.'); return
    if code == 'change_language':
        await message.answer('Til o‘zgartirish web panel orqali sozlanadi.' if lang == 'uz' else 'Язык меняется через web-панель.'); return
    await message.answer(f"✅ <b>{text}</b> buttoni ruxsatli. Bu modul keyingi phase’da to‘liq ulanadi.", parse_mode='HTML')
