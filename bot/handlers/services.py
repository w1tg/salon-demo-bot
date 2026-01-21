import json
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.keyboards.inline import service_categories_keyboard, services_keyboard, masters_keyboard
from bot.database.crud import get_services, get_service_categories, get_service_by_id, get_masters

router = Router()

WEBAPP_URL = "https://w1tg.github.io/salon-demo-webapp/"


@router.message(F.text == "📋 Услуги")
async def show_services_menu(message: Message):
    categories = await get_service_categories()

    builder = InlineKeyboardBuilder()
    for cat in categories:
        emoji = {"Волосы": "💇", "Ногти": "💅", "Массаж": "💆"}.get(cat, "✨")
        builder.button(text=f"{emoji} {cat}", callback_data=f"category:{cat}")
    builder.button(text="📱 Открыть каталог", web_app=WebAppInfo(url=WEBAPP_URL))
    builder.adjust(2, 1)

    await message.answer(
        "📋 <b>Наши услуги</b>\n\n"
        "Выберите категорию или откройте каталог:",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "services_menu")
async def show_services_menu_callback(callback: CallbackQuery):
    if not callback.message:
        await callback.answer()
        return

    categories = await get_service_categories()
    await callback.message.edit_text(  # type: ignore[union-attr]
        "📋 <b>Наши услуги</b>\n\n"
        "Выберите категорию:",
        reply_markup=service_categories_keyboard(categories),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("category:"))
async def show_category_services(callback: CallbackQuery):
    if not callback.message or not callback.data:
        await callback.answer()
        return

    category = callback.data.split(":")[1]
    services = await get_services(category)

    text = f"📋 <b>{category}</b>\n\n"
    for s in services:
        text += f"• <b>{s['name']}</b> — {s['price']}₽\n"
        if s['description']:
            text += f"  {s['description']}\n"
        text += f"  ⏱ {s['duration_minutes']} мин\n\n"

    # Build keyboard with services and back button
    builder = InlineKeyboardBuilder()
    for service in services:
        builder.button(
            text=f"📅 {service['name']}",
            callback_data=f"book_service:{service['id']}"
        )
    builder.button(text="◀️ Назад к категориям", callback_data="services_menu")
    builder.adjust(1)

    await callback.message.edit_text(  # type: ignore[union-attr]
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("show_service:"))
async def show_service_details(callback: CallbackQuery):
    if not callback.message or not callback.data:
        await callback.answer()
        return

    service_id = int(callback.data.split(":")[1])
    service = await get_service_by_id(service_id)

    if not service:
        await callback.answer("Услуга не найдена", show_alert=True)
        return

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"💇 <b>{service['name']}</b>\n\n"
        f"📝 {service['description'] or 'Описание отсутствует'}\n\n"
        f"💰 Стоимость: {service['price']}₽\n"
        f"⏱ Длительность: {service['duration_minutes']} мин\n\n"
        "Хотите записаться?",
        reply_markup=services_keyboard([service], for_booking=True),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(F.web_app_data)
async def handle_webapp_data(message: Message):
    """Handle data from WebApp when user selects a service."""
    if not message.web_app_data:
        return

    try:
        data = json.loads(message.web_app_data.data)

        if data.get("action") == "book_service":
            service_id = data.get("service_id")
            service = await get_service_by_id(service_id)

            if not service:
                await message.answer("Услуга не найдена")
                return

            masters = await get_masters(service_id)

            await message.answer(
                f"💇 <b>{service['name']}</b>\n"
                f"💰 Цена: {service['price']}₽\n"
                f"⏱ Длительность: {service['duration_minutes']} мин\n\n"
                "Выберите мастера:",
                reply_markup=masters_keyboard(masters, service_id),
                parse_mode="HTML",
            )
    except json.JSONDecodeError:
        await message.answer("Ошибка обработки данных")
