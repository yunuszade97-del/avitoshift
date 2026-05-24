import os
import aiosqlite
from bot.config import settings

CREATE_USERS_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    user_id         INTEGER PRIMARY KEY,
    username        TEXT,
    first_name      TEXT,
    status          TEXT DEFAULT 'new'
        CHECK(status IN ('new','clicked_link','completed','blocked')),
    join_date       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_ping_date  TIMESTAMP,
    ping_count      INTEGER DEFAULT 0,
    source          TEXT DEFAULT 'organic'
);
"""


async def init_db() -> None:
    """Создаёт директорию и таблицу users, если они не существуют. Применяет миграции."""
    db_path = settings.DB_PATH
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    async with aiosqlite.connect(db_path) as db:
        await db.execute(CREATE_USERS_TABLE)
        # Миграция T-022: добавить колонку ab_variant (игнорировать если уже есть)
        try:
            await db.execute(
                "ALTER TABLE users ADD COLUMN ab_variant TEXT DEFAULT NULL"
            )
        except Exception:
            pass  # Колонка уже существует
        await db.commit()
