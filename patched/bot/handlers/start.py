from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards.main_menu import main_menu_keyboard
from services.employee_service import get_active_buttons, get_employee_by_telegram_id

router = Router()

@router.message(CommandStart())
async def start_handler(message: Message):
    user = message.from_user
    employee, account, status = await get_employee_by_telegram_id(
        telegram_id=user.id,
        username=user.username or '',
        first_name=user.first_name or '',
        last_name=user.last_name or '',
    )

    if status == 'not_found':
        await message.answer(
            "⛔ Sizga Control Panel botidan foydalanishga ruxsat berilmagan.\n"
            f"Telegram ID: <code>{user.id}</code>\n\n"
            "Admin web panelda shu IDni xodimga biriktirishi kerak.",
            parse_mode='HTML',
        )
        return

    if status == 'blocked':
        await message.answer("⛔ Sizning bot ruxsatingiz bloklangan yoki xodim profilingiz faol emas.")
        return

    buttons = await get_active_buttons(employee.role_id)
    lang = employee.language or 'uz'
    if lang == 'ru':
        text = (
            f"✅ Добро пожаловать, {employee.full_name}!\n"
            f"Роль: {employee.role.name_ru or employee.role.name_uz if employee.role else '—'}\n"
            "Ниже показаны только разрешённые для вас кнопки."
        )
    else:
        text = (
            f"✅ Xush kelibsiz, {employee.full_name}!\n"
            f"Rol: {employee.role.name_uz if employee.role else '—'}\n"
            "Quyida faqat sizga ruxsat berilgan buttonlar chiqdi."
        )
    await message.answer(text, reply_markup=main_menu_keyboard(buttons, lang))
