import logging
from datetime import datetime, timedelta

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from bot.database.crud import get_upcoming_bookings, mark_reminder_sent
from bot.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

scheduler = AsyncIOScheduler()


async def send_reminders(bot: Bot):
    """Send reminders for upcoming bookings."""
    try:
        # Get bookings for next 24 hours that haven't been reminded
        bookings = await get_upcoming_bookings(hours_ahead=24)

        for booking in bookings:
            try:
                booking_datetime = datetime.strptime(
                    f"{booking['booking_date']} {booking['booking_time']}",
                    "%Y-%m-%d %H:%M"
                )
                time_until = booking_datetime - datetime.now()

                # Send reminder if within 24h and > 1h away
                if timedelta(hours=1) < time_until <= timedelta(hours=24):
                    if not booking.get('reminder_24h_sent'):
                        await bot.send_message(
                            booking['user_id'],
                            f"🔔 <b>Напоминание о записи</b>\n\n"
                            f"Завтра в {booking['booking_time']} вы записаны:\n"
                            f"📋 {booking['service_name']}\n"
                            f"👤 Мастер: {booking['master_name']}\n"
                            f"📍 {settings.business_address}\n\n"
                            f"Ждём вас!",
                            parse_mode="HTML",
                        )
                        await mark_reminder_sent(booking['id'], '24h')
                        logger.info(f"Sent 24h reminder for booking {booking['id']}")

                # Send reminder if within 2 hours
                elif timedelta(minutes=30) < time_until <= timedelta(hours=2):
                    if not booking.get('reminder_2h_sent'):
                        await bot.send_message(
                            booking['user_id'],
                            f"⏰ <b>Скоро ваша запись!</b>\n\n"
                            f"Через {int(time_until.total_seconds() // 3600)} ч. "
                            f"{int((time_until.total_seconds() % 3600) // 60)} мин.\n"
                            f"📋 {booking['service_name']}\n"
                            f"👤 Мастер: {booking['master_name']}\n\n"
                            f"📍 {settings.business_address}",
                            parse_mode="HTML",
                        )
                        await mark_reminder_sent(booking['id'], '2h')
                        logger.info(f"Sent 2h reminder for booking {booking['id']}")

            except Exception as e:
                logger.error(f"Failed to send reminder for booking {booking['id']}: {e}")

    except Exception as e:
        logger.error(f"Error in send_reminders job: {e}")


def setup_scheduler(bot: Bot):
    """Setup and start the scheduler."""
    # Run every 15 minutes
    scheduler.add_job(
        send_reminders,
        IntervalTrigger(minutes=15),
        args=[bot],
        id="send_reminders",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started")


def shutdown_scheduler():
    """Shutdown the scheduler gracefully."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
