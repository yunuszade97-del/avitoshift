import os
from dotenv import load_dotenv

load_dotenv()

# Telethon credentials
API_ID = int(os.getenv("TELETHON_API_ID") or "0")
API_HASH = os.getenv("TELETHON_API_HASH", "")

# Parser settings
CHATS_TO_PARSE: list[str] = [
    # Сюда добавлять username или ID чатов для парсинга
    # Примеры: "studentjobs", "rabota_msk", "-1001234567890"
]
PARSE_DELAY_MIN = 2       # Минимальная задержка между запросами (сек)
PARSE_DELAY_MAX = 5       # Максимальная задержка
MAX_USERS_PER_CHAT = 500  # Лимит юзеров на один чат
ACTIVITY_DAYS = 30        # Только активные за N дней

# Sender settings
ACCOUNTS_DIR = "traffic/accounts"       # Папка с .session файлами
MESSAGE_DELAY_MIN = 30                  # Мин. задержка между сообщениями (сек)
MESSAGE_DELAY_MAX = 90                  # Макс. задержка
DAILY_LIMIT_PER_ACCOUNT = 30           # Лимит сообщений в день на аккаунт
ROTATE_AFTER = 10                       # Менять аккаунт каждые N сообщений

# Текст рассылки
LEAD_MAGNET_TEXT = """
🔥 Хочешь подработать на выходных?

Помогу быстро стартовать на Авито Подработка:
✅ Пошаговая инструкция с нуля
✅ Гайд по максимальному заработку на первых заказах

Без опыта, без вложений.

👉 Подробности: https://t.me/YOUR_BOT_USERNAME
"""

# Пути к файлам
PARSED_USERS_FILE = "data/parsed_users.csv"
SEND_LOG_FILE = "data/send_log.csv"
