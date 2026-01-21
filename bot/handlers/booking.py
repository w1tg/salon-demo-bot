import logging
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from datetime import datetime

from bot.keyboards.inline import (
    services_keyboard,
    masters_keyboard,
    calendar_keyboard,
    time_slots_keyboard,
    booking_confirm_keyboard,
    my_bookings_keyboard,
    back_to_menu_keyboard,
)
from bot.database.crud import (
    get_services,
    get_service_by_id,
    get_masters,
    get_master_by_id,
    create_booking,
    get_user_bookings,
    cancel_booking,
    get_booked_times,
    get_booking_by_id,
    SlotAlreadyBookedError,
)
from bot.config import get_settings

logger = logging.getLogger(__name__)
router = Router()
settings = get_settings()

# Track processed callbacks to prevent double-click
_processed_callbacks: set[str] = set()


def _get_callback_key(callback: CallbackQuery) -> str:
    """Generate unique key for callback to detect duplicates."""
    return f"{callback.from_user.id if callback.from_user else 0}:{callback.data}:{callback.message.message_id if callback.message else 0}"


@router.message(F.text == "📅 Записаться")
async def booking_start_message(message: Message):
    services = await get_services()
    await message.answer(
        "📅 <b>Запись на услугу</b>\n\n"
        "Выберите услугу:",
        reply_markup=services_keyboard(services, for_booking=True),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "booking_start")
async def booking_start_callback(callback: CallbackQuery):
    if not callback.message:
        await callback.answer()
        return

    services = await get_services()
    await callback.message.edit_text(  # type: ignore[union-attr]
        "📅 <b>Запись на услугу</b>\n\n"
        "Выберите услугу:",
        reply_markup=services_keyboard(services, for_booking=True),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("book_service:"))
async def select_service(callback: CallbackQuery):
    if not callback.message or not callback.data:
        await callback.answer()
        return

    service_id = int(callback.data.split(":")[1])
    service = await get_service_by_id(service_id)
    if not service:
        await callback.answer("Услуга не найдена", show_alert=True)
        return

    masters = await get_masters(service_id)

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"💇 <b>{service['name']}</b>\n"
        f"💰 Цена: {service['price']}₽\n"
        f"⏱ Длительность: {service['duration_minutes']} мин\n\n"
        "Выберите мастера:",
        reply_markup=masters_keyboard(masters, service_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("book_master:"))
async def select_master(callback: CallbackQuery):
    if not callback.message or not callback.data:
        await callback.answer()
        return

    _, service_id_str, master_id_str = callback.data.split(":")
    service_id, master_id = int(service_id_str), int(master_id_str)

    master = await get_master_by_id(master_id)
    if not master:
        await callback.answer("Мастер не найден", show_alert=True)
        return

    now = datetime.now()

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"👤 Мастер: <b>{master['name']}</b> ⭐{master['rating']}\n\n"
        "Выберите дату:",
        reply_markup=calendar_keyboard(now.year, now.month, service_id, master_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cal_nav:"))
async def calendar_navigate(callback: CallbackQuery):
    if not callback.message or not callback.data:
        await callback.answer()
        return

    _, service_id_str, master_id_str, year_str, month_str = callback.data.split(":")
    service_id, master_id = int(service_id_str), int(master_id_str)
    year, month = int(year_str), int(month_str)

    master = await get_master_by_id(master_id)
    if not master:
        await callback.answer("Мастер не найден", show_alert=True)
        return

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"👤 Мастер: <b>{master['name']}</b> ⭐{master['rating']}\n\n"
        "Выберите дату:",
        reply_markup=calendar_keyboard(year, month, service_id, master_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("book_date:"))
async def select_date(callback: CallbackQuery):
    if not callback.message or not callback.data:
        await callback.answer()
        return

    _, service_id_str, master_id_str, date = callback.data.split(":")
    service_id, master_id = int(service_id_str), int(master_id_str)

    booked = await get_booked_times(master_id, date)

    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    await callback.message.edit_text(  # type: ignore[union-attr]
        f"📅 Дата: <b>{date_formatted}</b>\n\n"
        "Выберите время:",
        reply_markup=time_slots_keyboard(service_id, master_id, date, booked),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("book_time:"))
async def confirm_booking(callback: CallbackQuery, bot: Bot):
    if not callback.message or not callback.data or not callback.from_user:
        await callback.answer()
        return

    # Prevent double-click: answer immediately and check for duplicates
    callback_key = _get_callback_key(callback)
    if callback_key in _processed_callbacks:
        await callback.answer("Запись уже обрабатывается...", show_alert=False)
        return

    _processed_callbacks.add(callback_key)

    try:
        _, service_id_str, master_id_str, date, time = callback.data.split(":", maxsplit=4)
        service_id, master_id = int(service_id_str), int(master_id_str)

        service = await get_service_by_id(service_id)
        master = await get_master_by_id(master_id)
        if not service or not master:
            await callback.answer("Данные не найдены", show_alert=True)
            return

        user = callback.from_user
        user_name = user.full_name or user.username or str(user.id)

        try:
            booking_id = await create_booking(
                user_id=user.id,
                user_name=user_name,
                service_id=service_id,
                master_id=master_id,
                booking_date=date,
                booking_time=time,
            )
        except SlotAlreadyBookedError:
            await callback.answer(
                "⚠️ Это время уже занято! Выберите другое.",
                show_alert=True
            )
            # Refresh time slots to show updated availability
            booked = await get_booked_times(master_id, date)
            date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
            await callback.message.edit_text(  # type: ignore[union-attr]
                f"📅 Дата: <b>{date_formatted}</b>\n\n"
                "⚠️ <i>Время было занято. Выберите другое:</i>",
                reply_markup=time_slots_keyboard(service_id, master_id, date, booked),
                parse_mode="HTML",
            )
            return

        date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")

        await callback.message.edit_text(  # type: ignore[union-attr]
            "✅ <b>Вы записаны!</b>\n\n"
            f"📋 Услуга: {service['name']}\n"
            f"👤 Мастер: {master['name']}\n"
            f"📅 Дата: {date_formatted}\n"
            f"🕐 Время: {time}\n"
            f"💰 Стоимость: {service['price']}₽\n\n"
            f"📍 Адрес: {settings.business_address}\n\n"
            "Ждём вас! 💫",
            reply_markup=booking_confirm_keyboard(booking_id),
            parse_mode="HTML",
        )

        # Notify admin
        try:
            await bot.send_message(
                settings.admin_id,
                f"🆕 <b>Новая запись!</b>\n\n"
                f"👤 Клиент: {user_name} (@{user.username or 'нет'})\n"
                f"📋 Услуга: {service['name']}\n"
                f"👤 Мастер: {master['name']}\n"
                f"📅 Дата: {date_formatted} в {time}\n"
                f"💰 Стоимость: {service['price']}₽",
                parse_mode="HTML",
            )
        except Exception as e:
            logger.warning(f"Failed to notify admin about new booking: {e}")

        await callback.answer("Запись создана! ✅")
        logger.info(f"Booking created: user={user.id}, service={service_id}, master={master_id}, date={date} {time}")

    finally:
        # Clean up processed callback after some time (allow re-booking)
        _processed_callbacks.discard(callback_key)


@router.message(F.text == "📖 Мои записи")
async def my_bookings(message: Message):
    if not message.from_user:
        return

    bookings = await get_user_bookings(message.from_user.id)

    if not bookings:
        await message.answer(
            "📖 <b>Мои записи</b>\n\n"
            "У вас пока нет активных записей.\n"
            "Нажмите «📅 Записаться» чтобы создать запись.",
            parse_mode="HTML",
        )
        return

    text = "📖 <b>Ваши записи:</b>\n\n"
    for b in bookings:
        date_formatted = datetime.strptime(b['booking_date'], "%Y-%m-%d").strftime("%d.%m.%Y")
        text += (
            f"• {b['service_name']}\n"
            f"  👤 {b['master_name']}, {date_formatted} в {b['booking_time']}\n"
            f"  💰 {b['price']}₽\n\n"
        )

    await message.answer(
        text,
        reply_markup=my_bookings_keyboard(bookings),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("cancel_booking:"))
async def cancel_booking_handler(callback: CallbackQuery, bot: Bot):
    if not callback.message or not callback.data or not callback.from_user:
        await callback.answer()
        return

    booking_id = int(callback.data.split(":")[1])
    booking = await get_booking_by_id(booking_id)

    if not booking:
        await callback.answer("Запись не найдена", show_alert=True)
        return

    success = await cancel_booking(booking_id)

    if success:
        await callback.message.edit_text(  # type: ignore[union-attr]
            "❌ <b>Запись отменена</b>\n\n"
            f"Услуга: {booking['service_name']}\n"
            f"Дата: {booking['booking_date']} в {booking['booking_time']}\n\n"
            "Будем рады видеть вас снова!",
            reply_markup=back_to_menu_keyboard(),
            parse_mode="HTML",
        )

        # Notify admin
        try:
            user = callback.from_user
            await bot.send_message(
                settings.admin_id,
                f"❌ <b>Запись отменена</b>\n\n"
                f"👤 Клиент: {user.full_name} (@{user.username or 'нет'})\n"
                f"📋 Услуга: {booking['service_name']}\n"
                f"📅 Была на: {booking['booking_date']} в {booking['booking_time']}",
                parse_mode="HTML",
            )
        except Exception as e:
            logger.warning(f"Failed to notify admin about cancelled booking: {e}")

        await callback.answer("Запись отменена")
        logger.info(f"Booking cancelled: id={booking_id}, user={callback.from_user.id}")
    else:
        await callback.answer("Не удалось отменить запись", show_alert=True)


@router.callback_query(F.data == "ignore")
async def ignore_callback(callback: CallbackQuery):
    await callback.answer()
