import sqlite3
from datetime import datetime, timedelta

from .models import get_db


class SlotAlreadyBookedError(Exception):
    """Raised when trying to book an already taken slot."""
    pass


async def get_services(category: str | None = None) -> list[dict]:
    db = await get_db()
    if category:
        cursor = await db.execute(
            "SELECT * FROM services WHERE category = ? ORDER BY name",
            (category,)
        )
    else:
        cursor = await db.execute("SELECT * FROM services ORDER BY category, name")
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def get_service_categories() -> list[str]:
    db = await get_db()
    cursor = await db.execute("SELECT DISTINCT category FROM services ORDER BY category")
    rows = await cursor.fetchall()
    return [row[0] for row in rows]


async def get_service_by_id(service_id: int) -> dict | None:
    db = await get_db()
    cursor = await db.execute("SELECT * FROM services WHERE id = ?", (service_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def get_masters(service_id: int | None = None) -> list[dict]:
    db = await get_db()
    if service_id:
        cursor = await db.execute("""
            SELECT m.* FROM masters m
            JOIN master_services ms ON m.id = ms.master_id
            WHERE ms.service_id = ?
            ORDER BY m.rating DESC
        """, (service_id,))
    else:
        cursor = await db.execute("SELECT * FROM masters ORDER BY rating DESC")
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def get_master_by_id(master_id: int) -> dict | None:
    db = await get_db()
    cursor = await db.execute("SELECT * FROM masters WHERE id = ?", (master_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def create_booking(
    user_id: int,
    user_name: str,
    service_id: int,
    master_id: int,
    booking_date: str,
    booking_time: str,
) -> int:
    """Create a booking. Raises SlotAlreadyBookedError if slot is taken."""
    db = await get_db()
    try:
        cursor = await db.execute(
            """
            INSERT INTO bookings (user_id, user_name, service_id, master_id, booking_date, booking_time)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, user_name, service_id, master_id, booking_date, booking_time)
        )
        await db.commit()
        return cursor.lastrowid or 0
    except sqlite3.IntegrityError:
        raise SlotAlreadyBookedError("Это время уже занято. Выберите другое.")


async def get_user_bookings(user_id: int, status: str = "confirmed") -> list[dict]:
    db = await get_db()
    cursor = await db.execute(
        """
        SELECT b.*, s.name as service_name, s.price, m.name as master_name
        FROM bookings b
        JOIN services s ON b.service_id = s.id
        JOIN masters m ON b.master_id = m.id
        WHERE b.user_id = ? AND b.status = ?
        ORDER BY b.booking_date, b.booking_time
        """,
        (user_id, status)
    )
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def get_booking_by_id(booking_id: int) -> dict | None:
    db = await get_db()
    cursor = await db.execute(
        """
        SELECT b.*, s.name as service_name, s.price, m.name as master_name
        FROM bookings b
        JOIN services s ON b.service_id = s.id
        JOIN masters m ON b.master_id = m.id
        WHERE b.id = ?
        """,
        (booking_id,)
    )
    row = await cursor.fetchone()
    return dict(row) if row else None


async def cancel_booking(booking_id: int) -> bool:
    db = await get_db()
    cursor = await db.execute(
        "UPDATE bookings SET status = 'cancelled' WHERE id = ? AND status = 'confirmed'",
        (booking_id,)
    )
    await db.commit()
    return cursor.rowcount > 0


async def save_feedback(user_id: int, user_name: str, message: str) -> int:
    db = await get_db()
    cursor = await db.execute(
        "INSERT INTO feedback (user_id, user_name, message) VALUES (?, ?, ?)",
        (user_id, user_name, message)
    )
    await db.commit()
    return cursor.lastrowid or 0


async def get_booked_times(master_id: int, date: str) -> list[str]:
    """Get already booked time slots for a master on a specific date."""
    db = await get_db()
    cursor = await db.execute(
        """
        SELECT booking_time FROM bookings
        WHERE master_id = ? AND booking_date = ? AND status = 'confirmed'
        """,
        (master_id, date)
    )
    rows = await cursor.fetchall()
    return [row[0] for row in rows]


async def get_upcoming_bookings(hours_ahead: int = 24) -> list[dict]:
    """Get confirmed bookings within the next N hours for reminders."""
    db = await get_db()
    now = datetime.now()
    end_time = now + timedelta(hours=hours_ahead)

    cursor = await db.execute(
        """
        SELECT b.*, s.name as service_name, m.name as master_name
        FROM bookings b
        JOIN services s ON b.service_id = s.id
        JOIN masters m ON b.master_id = m.id
        WHERE b.status = 'confirmed'
          AND datetime(b.booking_date || ' ' || b.booking_time) > ?
          AND datetime(b.booking_date || ' ' || b.booking_time) <= ?
        ORDER BY b.booking_date, b.booking_time
        """,
        (now.strftime("%Y-%m-%d %H:%M"), end_time.strftime("%Y-%m-%d %H:%M"))
    )
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def mark_reminder_sent(booking_id: int, reminder_type: str) -> None:
    """Mark a reminder as sent (24h or 2h)."""
    db = await get_db()
    column = "reminder_24h_sent" if reminder_type == "24h" else "reminder_2h_sent"
    await db.execute(
        f"UPDATE bookings SET {column} = 1 WHERE id = ?",
        (booking_id,)
    )
    await db.commit()


async def is_slot_available(master_id: int, date: str, time: str) -> bool:
    """Check if a time slot is available for booking."""
    db = await get_db()
    cursor = await db.execute(
        """
        SELECT COUNT(*) FROM bookings
        WHERE master_id = ? AND booking_date = ? AND booking_time = ? AND status = 'confirmed'
        """,
        (master_id, date, time)
    )
    row = await cursor.fetchone()
    return row[0] == 0 if row else True
