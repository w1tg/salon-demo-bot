from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from bot.keyboards.reply import main_menu_keyboard
from bot.config import get_settings

router = Router()
settings = get_settings()


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        f"👋 Добро пожаловать в <b>{settings.business_name}</b>!\n\n"
        "Я помогу вам:\n"
        "├ 📅 Записаться на услугу\n"
        "├ 📋 Посмотреть услуги и цены\n"
        "├ ❓ Ответить на вопросы\n"
        "└ 📍 Узнать как нас найти\n\n"
        "Выберите действие в меню 👇",
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )
