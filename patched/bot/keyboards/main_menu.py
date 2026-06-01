from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def button_title(button: dict, language: str = 'uz') -> str:
    if language == 'ru' and button.get('title_ru'):
        return button['title_ru']
    return button.get('title_uz') or button.get('code', '')


def main_menu_keyboard(buttons: list[dict], language: str = 'uz') -> ReplyKeyboardMarkup:
    rows = []
    current = []
    for item in buttons:
        current.append(KeyboardButton(text=button_title(item, language)))
        if len(current) == 2:
            rows.append(current)
            current = []
    if current:
        rows.append(current)
    if not rows:
        rows = [[KeyboardButton(text='ℹ️ Yordam' if language == 'uz' else 'ℹ️ Помощь')]]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, input_field_placeholder='Button tanlang' if language == 'uz' else 'Выберите кнопку')
