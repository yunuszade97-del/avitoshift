"""
Парсер Telegram-чатов для сбора целевой аудитории.
Standalone-скрипт. Запуск: python -m traffic.parser

Перед запуском:
1. Положить .session файл в traffic/accounts/
2. Заполнить CHATS_TO_PARSE в traffic/config.py
3. Указать TELETHON_API_ID и TELETHON_API_HASH в .env
"""
import asyncio
import csv
import logging
import os
import random
from datetime import datetime

from telethon import TelegramClient
from telethon.tl.types import User

from traffic import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def get_session_path() -> str:
    """Находит первый .session файл в ACCOUNTS_DIR."""
    accounts_dir = config.ACCOUNTS_DIR
    os.makedirs(accounts_dir, exist_ok=True)
    for f in os.listdir(accounts_dir):
        if f.endswith(".session"):
            return os.path.join(accounts_dir, f.replace(".session", ""))
    raise FileNotFoundError(
        f"No .session files found in {accounts_dir}. "
        "Place at least one Telethon session file there."
    )


async def parse_chat(client: TelegramClient, chat: str, seen: set[int]) -> list[dict]:
    """Парсит участников одного чата."""
    users = []
    try:
        participants = await client.get_participants(
            chat, limit=config.MAX_USERS_PER_CHAT
        )
        for user in participants:
            if isinstance(user, User) and not user.bot and not user.deleted:
                if user.id not in seen:
                    seen.add(user.id)
                    users.append({
                        "user_id": user.id,
                        "username": user.username or "",
                        "first_name": user.first_name or "",
                        "chat_source": chat,
                        "parsed_date": datetime.now().isoformat(),
                    })
        logger.info(f"Chat '{chat}': {len(users)} new users parsed")
    except Exception as e:
        logger.error(f"Failed to parse chat '{chat}': {e}")
    return users


async def main():
    if not config.CHATS_TO_PARSE:
        logger.error("CHATS_TO_PARSE is empty. Add chats to traffic/config.py")
        return

    session_path = await get_session_path()
    client = TelegramClient(session_path, config.API_ID, config.API_HASH)

    await client.start()
    logger.info("Connected to Telegram")

    seen: set[int] = set()
    all_users: list[dict] = []

    for chat in config.CHATS_TO_PARSE:
        users = await parse_chat(client, chat, seen)
        all_users.extend(users)
        delay = random.uniform(config.PARSE_DELAY_MIN, config.PARSE_DELAY_MAX)
        logger.info(f"Waiting {delay:.1f}s before next chat...")
        await asyncio.sleep(delay)

    await client.disconnect()

    # Записать CSV
    os.makedirs(os.path.dirname(config.PARSED_USERS_FILE), exist_ok=True)
    with open(config.PARSED_USERS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["user_id", "username", "first_name", "chat_source", "parsed_date"])
        writer.writeheader()
        writer.writerows(all_users)

    logger.info(f"DONE: {len(all_users)} unique users saved to {config.PARSED_USERS_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
