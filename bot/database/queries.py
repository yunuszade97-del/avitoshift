from datetime import datetime, timezone
from typing import Optional
import aiosqlite
from bot.config import settings


async def create_user(
    user_id: int,
    username: str,
    first_name: str,
    source: str = "organic",
) -> None:
    """INSERT OR IGNORE — не падать если юзер уже есть."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute(
            """
            INSERT OR IGNORE INTO users (user_id, username, first_name, source)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, username, first_name, source),
        )
        await db.commit()


async def get_user(user_id: int) -> Optional[dict]:
    """SELECT * WHERE user_id = ?. Возвращает dict или None."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def update_status(user_id: int, status: str) -> None:
    """UPDATE status WHERE user_id = ?."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET status = ? WHERE user_id = ?",
            (status, user_id),
        )
        await db.commit()


async def get_users_for_followup(
    hours_since_join: int, max_ping_count: int
) -> list[dict]:
    """
    SELECT пользователей для фоллоу-апа:
    - join_date > hours_since_join часов назад
    - status IN ('new', 'clicked_link')
    - ping_count <= max_ping_count
    """
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT * FROM users
            WHERE join_date <= datetime('now', ? || ' hours')
              AND status IN ('new', 'clicked_link')
              AND ping_count <= ?
            """,
            (f"-{hours_since_join}", max_ping_count),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


async def update_last_ping(user_id: int) -> None:
    """UPDATE last_ping_date = now, ping_count += 1."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute(
            """
            UPDATE users
            SET last_ping_date = CURRENT_TIMESTAMP,
                ping_count = ping_count + 1
            WHERE user_id = ?
            """,
            (user_id,),
        )
        await db.commit()


async def get_stats() -> dict:
    """SELECT COUNT(*) GROUP BY status. Возвращает dict {status: count, total: N, conversion: X}."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        async with db.execute(
            "SELECT status, COUNT(*) as cnt FROM users GROUP BY status"
        ) as cursor:
            rows = await cursor.fetchall()

    counts = {row[0]: row[1] for row in rows}
    total = sum(counts.values())
    completed = counts.get("completed", 0)
    conversion = round(completed / total * 100, 1) if total else 0.0

    return {
        "total": total,
        "new": counts.get("new", 0),
        "clicked_link": counts.get("clicked_link", 0),
        "completed": completed,
        "blocked": counts.get("blocked", 0),
        "conversion": conversion,
    }


async def get_all_users() -> list[dict]:
    """SELECT * FROM users ORDER BY join_date DESC."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users ORDER BY join_date DESC"
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


async def get_active_user_ids() -> list[int]:
    """SELECT user_id FROM users WHERE status NOT IN ('blocked')."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        async with db.execute(
            "SELECT user_id FROM users WHERE status != 'blocked'"
        ) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]


async def get_source_stats() -> dict[str, int]:
    """SELECT source, COUNT(*) FROM users GROUP BY source."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        async with db.execute(
            "SELECT source, COUNT(*) FROM users GROUP BY source"
        ) as cursor:
            rows = await cursor.fetchall()
    return {row[0]: row[1] for row in rows}


async def update_ab_variant(user_id: int, variant: str) -> None:
    """UPDATE ab_variant WHERE user_id = ? (только если ещё не задан)."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET ab_variant = ? WHERE user_id = ? AND ab_variant IS NULL",
            (variant, user_id),
        )
        await db.commit()


async def get_ab_stats() -> list[dict]:
    """
    SELECT ab_variant, status, COUNT(*) FROM users
    WHERE ab_variant IS NOT NULL GROUP BY ab_variant, status.
    """
    async with aiosqlite.connect(settings.DB_PATH) as db:
        async with db.execute(
            """
            SELECT ab_variant, status, COUNT(*) as cnt
            FROM users
            WHERE ab_variant IS NOT NULL
            GROUP BY ab_variant, status
            """
        ) as cursor:
            rows = await cursor.fetchall()
    return [{"variant": row[0], "status": row[1], "count": row[2]} for row in rows]
