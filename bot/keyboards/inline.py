from aiogram.types import InlineKeyboardMarkup, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime, timedelta
import calendar


def services_keyboard(services: list[dict], for_booking: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    prefix = "book_service" if for_booking else "show_service"

    for service in services:
        builder.button(
            text=f"{service['name']} — {service['price']}₽",
            callback_data=f"{prefix}:{service['id']}"
        )

    builder.adjust(1)
    return builder.as_markup()


def service_categories_keyboard(categories: list[str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for cat in categories:
        emoji = {"Волосы": "💇", "Ногти": "💅", "Массаж": "💆"}.get(cat, "✨")
        builder.button(text=f"{emoji} {cat}", callback_data=f"category:{cat}")

    builder.adjust(2)
    return builder.as_markup()


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    """Keyboard with 'back to menu' button."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📅 Записаться ещё", callback_data="booking_start")
    return builder.as_markup()


def back_to_services_keyboard() -> InlineKeyboardMarkup:
    """Keyboard with 'back to services' button."""
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад к категориям", callback_data="services_menu")
    return builder.as_markup()


def masters_keyboard(masters: list[dict], service_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for master in masters:
        builder.button(
            text=f"{master['name']} ⭐{master['rating']}",
            callback_data=f"book_master:{service_id}:{master['id']}"
        )

    builder.button(text="◀️ Назад", callback_data="booking_start")
    builder.adjust(1)
    return builder.as_markup()


def calendar_keyboard(
    year: int,
    month: int,
    service_id: int,
    master_id: int
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    # Month navigation
    month_names = [
        "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
        "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    ]

    # Prev/Next month buttons
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1

    builder.button(text="◀️", callback_data=f"cal_nav:{service_id}:{master_id}:{prev_year}:{prev_month}")
    builder.button(text=f"{month_names[month]} {year}", callback_data="ignore")
    builder.button(text="▶️", callback_data=f"cal_nav:{service_id}:{master_id}:{next_year}:{next_month}")

    # Weekday headers
    for day in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]:
        builder.button(text=day, callback_data="ignore")

    # Calendar days
    cal = calendar.monthcalendar(year, month)
    today = datetime.now().date()

    for week in cal:
        for day in week:
            if day == 0:
                builder.button(text=" ", callback_data="ignore")
            else:
                date = datetime(year, month, day).date()
                if date < today or date > today + timedelta(days=30):
                    builder.button(text=str(day), callback_data="ignore")
                else:
                    date_str = date.strftime("%Y-%m-%d")
                    builder.button(
                        text=str(day),
                        callback_data=f"book_date:{service_id}:{master_id}:{date_str}"
                    )

    builder.button(text="◀️ Назад к мастерам", callback_data=f"book_service:{service_id}")
    builder.adjust(3, 7, 7, 7, 7, 7, 7, 1)
    return builder.as_markup()


def time_slots_keyboard(
    service_id: int,
    master_id: int,
    date: str,
    booked_times: list[str]
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    all_slots = [
        "10:00", "10:30", "11:00", "11:30",
        "12:00", "12:30", "13:00", "13:30",
        "14:00", "14:30", "15:00", "15:30",
        "16:00", "16:30", "17:00", "17:30",
        "18:00", "18:30", "19:00", "19:30",
    ]

    for slot in all_slots:
        if slot in booked_times:
            builder.button(text=f"❌ {slot}", callback_data="ignore")
        else:
            builder.button(
                text=slot,
                callback_data=f"book_time:{service_id}:{master_id}:{date}:{slot}"
            )

    builder.button(
        text="◀️ Назад к календарю",
        callback_data=f"book_master:{service_id}:{master_id}"
    )
    builder.adjust(4, 4, 4, 4, 4, 1)
    return builder.as_markup()


def booking_confirm_keyboard(booking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отменить запись", callback_data=f"cancel_booking:{booking_id}")
    return builder.as_markup()


def my_bookings_keyboard(bookings: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for b in bookings:
        builder.button(
            text=f"❌ Отменить: {b['service_name']} {b['booking_date']}",
            callback_data=f"cancel_booking:{b['id']}"
        )

    builder.adjust(1)
    return builder.as_markup()


def contacts_keyboard(
    lat: float,
    lon: float,
    phone: str,
    instagram: str = ""
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(
        text="📍 На карте",
        url=f"https://maps.google.com/?q={lat},{lon}"
    )

    if instagram:
        builder.button(text="📸 Instagram", url=instagram)

    builder.adjust(1)
    return builder.as_markup()


def webapp_services_button(webapp_url: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="📋 Открыть каталог",
        web_app=WebAppInfo(url=webapp_url)
    )
    return builder.as_markup()
