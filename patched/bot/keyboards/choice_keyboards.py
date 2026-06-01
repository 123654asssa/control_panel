from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

CANCEL_UZ = '❌ Bekor qilish'
CANCEL_RU = '❌ Отменить'
SKIP_UZ = '⏭ O‘tkazib yuborish'
SKIP_RU = '⏭ Пропустить'


def cancel_text(language='uz'):
    return CANCEL_RU if language == 'ru' else CANCEL_UZ


def skip_text(language='uz'):
    return SKIP_RU if language == 'ru' else SKIP_UZ


def choice_keyboard(items, language='uz', include_cancel=True, include_skip=False):
    """items: list[str]"""
    rows = []
    row = []
    for title in items:
        row.append(KeyboardButton(text=title))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    bottom = []
    if include_skip:
        bottom.append(KeyboardButton(text=skip_text(language)))
    if include_cancel:
        bottom.append(KeyboardButton(text=cancel_text(language)))
    if bottom:
        rows.append(bottom)
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def cancel_keyboard(language='uz', include_skip=False):
    row = []
    if include_skip:
        row.append(KeyboardButton(text=skip_text(language)))
    row.append(KeyboardButton(text=cancel_text(language)))
    return ReplyKeyboardMarkup(keyboard=[row], resize_keyboard=True)
