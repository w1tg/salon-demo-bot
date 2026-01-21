from aiogram import Router, F
from aiogram.types import Message

from bot.keyboards.inline import contacts_keyboard
from bot.config import get_settings

router = Router()
settings = get_settings()


@router.message(F.text == "📍 Контакты")
async def show_contacts(message: Message):
    await message.answer(
        f"📍 <b>Как нас найти</b>\n\n"
        f"🏠 Адрес: {settings.business_address}\n"
        f"🕐 Время работы: {settings.business_hours}\n"
        f"📞 Телефон: {settings.business_phone}\n\n"
        "Ждём вас!",
        reply_markup=contacts_keyboard(
            lat=settings.business_lat,
            lon=settings.business_lon,
            phone=settings.business_phone,
            instagram=settings.business_instagram,
        ),
        parse_mode="HTML",
    )

    # Send location
    await message.answer_location(
        latitude=settings.business_lat,
        longitude=settings.business_lon,
    )
