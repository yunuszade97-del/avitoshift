import asyncio
import logging

from aiogram import Bot, Dispatcher

from bot.config import settings
from bot.database.models import init_db
from bot.handlers import all_routers
from bot.scheduler.followups import setup_scheduler

logging.basicConfig(level=logging.INFO)


async def main() -> None:
    await init_db()

    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()

    for router in all_routers:
        dp.include_router(router)

    scheduler = setup_scheduler(bot)
    scheduler.start()
    logging.info("Scheduler started")

    try:
        logging.info("Bot started")
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        logging.info("Scheduler stopped")


if __name__ == "__main__":
    asyncio.run(main())
