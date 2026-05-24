import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from bot.database import queries
from bot.keyboards.inline import get_instruction_kb, worked_shift_kb
from bot import texts

logger = logging.getLogger(__name__)

# Конфигурация волн — порядок важен (от меньшего к большему)
WAVES = [
    {
        "hours": 24,
        "max_ping": 0,
        "text": texts.FOLLOWUP_24H,
        "keyboard": get_instruction_kb(),
    },
    {
        "hours": 72,
        "max_ping": 1,
        "text": texts.FOLLOWUP_3D,
        "keyboard": worked_shift_kb(),
    },
    {
        "hours": 240,
        "max_ping": 2,
        "text": texts.FOLLOWUP_10D,
        "keyboard": worked_shift_kb(),
    },
]


async def send_followups(bot: Bot) -> None:
    """Основная задача — проверяет все 3 волны и рассылает."""
    for wave in WAVES:
        users = await queries.get_users_for_followup(
            hours_since_join=wave["hours"],
            max_ping_count=wave["max_ping"],
        )
        for user in users:
            try:
                await bot.send_message(
                    chat_id=user["user_id"],
                    text=wave["text"],
                    parse_mode="HTML",
                    reply_markup=wave["keyboard"],
                )
                await queries.update_last_ping(user["user_id"])
                logger.info(f"Followup sent to {user['user_id']} (wave {wave['hours']}h)")
            except TelegramForbiddenError:
                await queries.update_status(user["user_id"], "blocked")
                logger.warning(f"User {user['user_id']} blocked the bot")
            except Exception as e:
                logger.error(f"Failed to send followup to {user['user_id']}: {e}")
            await asyncio.sleep(0.5)


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    """Создаёт и возвращает настроенный scheduler."""
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        send_followups,
        "interval",
        hours=1,
        args=[bot],
        id="followups",
        replace_existing=True,
    )
    return scheduler
