"""
Рассыльщик лид-магнита по собранной базе.
Standalone-скрипт. Запуск: python -m traffic.sender

Перед запуском:
1. Запустить парсер: python -m traffic.parser
2. Положить .session файлы в traffic/accounts/
3. Настроить LEAD_MAGNET_TEXT в traffic/config.py
"""
import asyncio
import csv
import logging
import os
import random
from datetime import datetime

from telethon import TelegramClient
from telethon.errors import (
    FloodWaitError,
    PeerFloodError,
    UserPrivacyRestrictedError,
)

from traffic import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_all_sessions() -> list[str]:
    """Возвращает список путей к .session файлам."""
    accounts_dir = config.ACCOUNTS_DIR
    os.makedirs(accounts_dir, exist_ok=True)
    sessions = []
    for f in os.listdir(accounts_dir):
        if f.endswith(".session"):
            sessions.append(os.path.join(accounts_dir, f.replace(".session", "")))
    if not sessions:
        raise FileNotFoundError(f"No .session files in {accounts_dir}")
    return sessions


def load_parsed_users() -> list[dict]:
    """Читает CSV с юзерами."""
    if not os.path.exists(config.PARSED_USERS_FILE):
        raise FileNotFoundError(
            f"{config.PARSED_USERS_FILE} not found. Run parser first."
        )
    with open(config.PARSED_USERS_FILE, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_already_sent() -> set[str]:
    """Читает лог отправок, возвращает set user_id со статусом sent."""
    sent = set()
    if os.path.exists(config.SEND_LOG_FILE):
        with open(config.SEND_LOG_FILE, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("status") == "sent":
                    sent.add(row["user_id"])
    return sent


def append_log(user_id: str, status: str, account: str):
    """Дописывает строку в лог отправок."""
    file_exists = os.path.exists(config.SEND_LOG_FILE)
    with open(config.SEND_LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["user_id", "status", "timestamp", "account_used"])
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            "user_id": user_id,
            "status": status,
            "timestamp": datetime.now().isoformat(),
            "account_used": os.path.basename(account),
        })


async def send_with_account(session_path: str, users: list[dict], already_sent: set[str]) -> int:
    """Отправляет сообщения через один аккаунт. Возвращает кол-во отправленных."""
    client = TelegramClient(session_path, config.API_ID, config.API_HASH)
    await client.start()
    account_name = os.path.basename(session_path)
    logger.info(f"Account '{account_name}' connected")

    sent_count = 0

    for user in users:
        uid = str(user["user_id"])
        if uid in already_sent:
            continue
        if sent_count >= config.DAILY_LIMIT_PER_ACCOUNT:
            logger.info(f"Account '{account_name}' daily limit reached ({config.DAILY_LIMIT_PER_ACCOUNT})")
            break

        try:
            await client.send_message(int(uid), config.LEAD_MAGNET_TEXT)
            append_log(uid, "sent", session_path)
            already_sent.add(uid)
            sent_count += 1
            logger.info(f"[{sent_count}] Sent to {uid}")

        except FloodWaitError as e:
            logger.warning(f"FloodWait: {e.seconds}s. Waiting...")
            append_log(uid, "flood_wait", session_path)
            await asyncio.sleep(e.seconds + 10)

        except PeerFloodError:
            logger.warning(f"PeerFlood on account '{account_name}'. Stopping this account.")
            append_log(uid, "peer_flood", session_path)
            break

        except UserPrivacyRestrictedError:
            logger.info(f"User {uid} has privacy restrictions. Skipping.")
            append_log(uid, "privacy", session_path)

        except Exception as e:
            logger.error(f"Error sending to {uid}: {e}")
            append_log(uid, "error", session_path)

        delay = random.uniform(config.MESSAGE_DELAY_MIN, config.MESSAGE_DELAY_MAX)
        await asyncio.sleep(delay)

    await client.disconnect()
    logger.info(f"Account '{account_name}' done: {sent_count} sent")
    return sent_count


async def main():
    sessions = get_all_sessions()
    users = load_parsed_users()
    already_sent = load_already_sent()

    logger.info(f"Loaded {len(users)} users, {len(already_sent)} already sent, {len(sessions)} accounts")

    total_sent = 0
    for session_path in sessions:
        remaining = [u for u in users if str(u["user_id"]) not in already_sent]
        if not remaining:
            logger.info("All users processed!")
            break
        count = await send_with_account(session_path, remaining, already_sent)
        total_sent += count

    logger.info(f"DONE: {total_sent} messages sent in total")


if __name__ == "__main__":
    asyncio.run(main())
