from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📅 Записаться"),
                KeyboardButton(text="📋 Услуги"),
            ],
            [
                KeyboardButton(text="❓ Частые вопросы"),
                KeyboardButton(text="📍 Контакты"),
            ],
            [
                KeyboardButton(text="💬 Написать нам"),
                KeyboardButton(text="📖 Мои записи"),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие",
    )
