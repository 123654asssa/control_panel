"""Telegram bot button constants for Control Panel.

Phase 2 keeps button codes stable so later stock/finance/sales modules can
attach real handlers without changing employee role settings.
"""

BUTTONS = {
    'profile': ('👤 Mening profilim', '👤 Мой профиль'),
    'my_reports': ('📋 Bugungi hisobotlarim', '📋 Мои отчёты за сегодня'),
    'correction_request': ('✏️ Tuzatish so‘rovi', '✏️ Запрос исправления'),
    'help': ('ℹ️ Yordam', 'ℹ️ Помощь'),
    'change_language': ('🌐 Tilni o‘zgartirish', '🌐 Изменить язык'),

    'stock_entry': ('🌾 Xomashyo kirim', '🌾 Приход сырья'),
    'stock_output': ('📦 Xomashyo chiqim', '📦 Расход сырья'),
    'warehouse_balance': ('🏚 Ombor qoldig‘i', '🏚 Остатки склада'),

    'sale': ('💰 Savdo', '💰 Продажа'),
    'debt_sale': ('🧾 Nasiya savdo', '🧾 Продажа в долг'),
    'money_in': ('⬇️ Pul oldim', '⬇️ Получил деньги'),
    'money_out': ('⬆️ Pul berdim', '⬆️ Выдал деньги'),

    'production_start': ('⚙️ Ishlab chiqarish boshlandi', '⚙️ Производство началось'),
    'production_output': ('🏭 Tayyor mahsulot chiqdi', '🏭 Выпуск готовой продукции'),
    'production_waste': ('♻️ Chiqindi/qoldiq', '♻️ Отходы/остаток'),
    'shift_report': ('🕒 Smena hisoboti', '🕒 Отчёт смены'),

    'scale_entry': ('🚚 Mashina keldi', '🚚 Машина прибыла'),
    'scale_today': ('⚖️ Bugungi tortishlarim', '⚖️ Мои взвешивания за сегодня'),

    'quality_check': ('🧪 Sifat tekshiruvi', '🧪 Проверка качества'),
    'humidity_check': ('💧 Namlik kiritish', '💧 Ввод влажности'),
    'quality_reject': ('⛔ Rad etilgan xomashyo', '⛔ Отклонённое сырьё'),

    'approvals': ('✅ Tasdiqlashlar', '✅ Подтверждения'),
    'daily_report': ('📊 Bugungi hisobot', '📊 Отчёт за сегодня'),
    'monthly_report': ('📈 Shu oy hisoboti', '📈 Отчёт за месяц'),
    'finance_report': ('💳 Pul hisoboti', '💳 Денежный отчёт'),
    'debts': ('📌 Nasiya / qarzdorlik', '📌 Долги'),
    'employee_report': ('👥 Xodimlar hisoboti', '👥 Отчёт сотрудников'),
    'alerts': ('🚨 Ogohlantirishlar', '🚨 Уведомления'),
    'backup_status': ('🛡 Backup holati', '🛡 Статус backup'),
    'web_link': ('🌍 Web panelga havola', '🌍 Ссылка на web-панель'),

    'debt_payment': ('💸 Qarz yopish', '💸 Закрыть долг'),
    'we_owe': ('📤 Bizning qarzimiz', '📤 Наши долги'),
    'they_owe': ('📥 Bizga qarzlar', '📥 Долги нам'),
    'pending_approvals': ('⏳ Tasdiq kutilmoqda', '⏳ Ожидает подтверждения'),
}

COMMON_BUTTON_CODES = ['profile', 'my_reports', 'correction_request', 'help', 'change_language']

ROLE_BUTTONS = {
    'super_admin': [
        'daily_report', 'monthly_report', 'approvals', 'correction_request',
        'warehouse_balance', 'finance_report', 'debts', 'employee_report',
        'alerts', 'backup_status', 'web_link', 'help', 'change_language',
    ],
    'boss': [
        'approvals', 'daily_report', 'monthly_report', 'warehouse_balance',
        'finance_report', 'debts', 'employee_report', 'alerts', 'web_link',
        'correction_request', 'help', 'change_language',
    ],
    'accountant': [
        'money_in', 'money_out', 'debt_payment', 'we_owe', 'they_owe',
        'finance_report', 'pending_approvals', 'correction_request', 'help',
        'change_language',
    ],
    'storekeeper': [
        'stock_entry', 'stock_output', 'sale', 'debt_sale', 'money_in',
        'money_out', 'warehouse_balance', 'my_reports', 'correction_request',
        'help', 'change_language',
    ],
    'production_manager': [
        'production_start', 'production_output', 'production_waste', 'sale',
        'debt_sale', 'money_in', 'money_out', 'shift_report', 'my_reports',
        'correction_request', 'help', 'change_language',
    ],
    'scale_operator': [
        'scale_entry', 'scale_today', 'my_reports', 'correction_request',
        'help', 'change_language',
    ],
    'technologist': [
        'quality_check', 'humidity_check', 'quality_reject', 'my_reports',
        'correction_request', 'help', 'change_language',
    ],
    'sales_manager': [
        'sale', 'debt_sale', 'money_in', 'money_out', 'debt_payment',
        'my_reports', 'correction_request', 'help', 'change_language',
    ],
}
