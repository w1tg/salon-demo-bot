import aiosqlite
from pathlib import Path

DATABASE_PATH = Path(__file__).parent.parent.parent / "data" / "bot.db"

_db_connection: aiosqlite.Connection | None = None


async def get_db() -> aiosqlite.Connection:
    global _db_connection
    if _db_connection is None:
        DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
        _db_connection = await aiosqlite.connect(DATABASE_PATH)
        _db_connection.row_factory = aiosqlite.Row
    return _db_connection


async def init_db():
    db = await get_db()

    await db.executescript("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price INTEGER NOT NULL,
            duration_minutes INTEGER NOT NULL,
            category TEXT DEFAULT 'Основные'
        );

        CREATE TABLE IF NOT EXISTS masters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialization TEXT,
            rating REAL DEFAULT 5.0,
            photo_url TEXT
        );

        CREATE TABLE IF NOT EXISTS master_services (
            master_id INTEGER,
            service_id INTEGER,
            PRIMARY KEY (master_id, service_id),
            FOREIGN KEY (master_id) REFERENCES masters(id),
            FOREIGN KEY (service_id) REFERENCES services(id)
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_name TEXT,
            service_id INTEGER NOT NULL,
            master_id INTEGER NOT NULL,
            booking_date TEXT NOT NULL,
            booking_time TEXT NOT NULL,
            status TEXT DEFAULT 'confirmed',
            reminder_24h_sent INTEGER DEFAULT 0,
            reminder_2h_sent INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (service_id) REFERENCES services(id),
            FOREIGN KEY (master_id) REFERENCES masters(id)
        );

        -- Prevent double booking same slot
        CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_booking_slot
        ON bookings (master_id, booking_date, booking_time)
        WHERE status = 'confirmed';

        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_name TEXT,
            message TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Insert demo data if empty
    cursor = await db.execute("SELECT COUNT(*) FROM services")
    row = await cursor.fetchone()
    count = row[0] if row else 0

    if count == 0:
        await db.executescript("""
            INSERT INTO services (name, description, price, duration_minutes, category) VALUES
            ('Женская стрижка', 'Стрижка любой сложности', 2500, 60, 'Волосы'),
            ('Мужская стрижка', 'Классическая мужская стрижка', 1500, 45, 'Волосы'),
            ('Окрашивание', 'Окрашивание в один тон', 5000, 120, 'Волосы'),
            ('Маникюр', 'Классический маникюр', 1800, 60, 'Ногти'),
            ('Маникюр + гель-лак', 'Маникюр с покрытием гель-лак', 2800, 90, 'Ногти'),
            ('Педикюр', 'Классический педикюр', 2500, 75, 'Ногти'),
            ('Массаж спины', 'Расслабляющий массаж', 3000, 45, 'Массаж'),
            ('Общий массаж', 'Массаж всего тела', 4500, 90, 'Массаж');

            INSERT INTO masters (name, specialization, rating) VALUES
            ('Анна', 'Парикмахер-стилист', 4.9),
            ('Мария', 'Мастер маникюра', 4.8),
            ('Елена', 'Массажист', 4.7),
            ('Ольга', 'Универсальный мастер', 4.6);

            INSERT INTO master_services (master_id, service_id) VALUES
            (1, 1), (1, 2), (1, 3),
            (2, 4), (2, 5), (2, 6),
            (3, 7), (3, 8),
            (4, 1), (4, 2), (4, 4), (4, 5);
        """)

    await db.commit()
