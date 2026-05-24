# 🚀 Avito Shift Bot

Telegram-бот для автоматизации реферальной воронки «Авито Подработка».

## Возможности

- Автоматический онбординг пользователей
- Выдача реферальной ссылки + пошаговая инструкция
- Верификация через скриншот + номер карты
- Админ-панель: одобрение/отклонение заявок
- Автоматические фоллоу-апы (24ч, 3 дня, 10 дней)
- Статистика воронки (`/stats`)

## Быстрый старт

### Локально

1. Установить зависимости:
   ```bash
   pip install -r requirements.txt
   ```

2. Настроить переменные окружения:
   ```bash
   cp .env.example .env
   # Заполнить BOT_TOKEN, ADMIN_ID, AVITO_REFERRAL_LINK
   ```

3. Запустить:
   ```bash
   python -m bot.main
   ```

### Docker

```bash
cp .env.example .env
# Заполнить .env
docker-compose up -d
```

## Команды бота

| Команда | Доступ | Описание |
|---------|--------|----------|
| `/start` | Все | Начало воронки |
| `/cancel` | Все | Отмена текущего действия |
| `/stats` | Админ | Статистика воронки |

## Переменные окружения

| Переменная | Обязательная | Описание |
|-----------|-------------|----------|
| `BOT_TOKEN` | ✅ | Токен от @BotFather |
| `ADMIN_ID` | ✅ | Telegram user_id админа |
| `AVITO_REFERRAL_LINK` | ✅ | Реферальная ссылка Авито |
| `DB_PATH` | ❌ | Путь к БД (default: `data/bot.db`) |

## Структура проекта

```
Avito Shift/
├── bot/
│   ├── main.py                 # Entry point: Bot + Dispatcher + Scheduler
│   ├── config.py               # Settings из .env
│   ├── texts.py                # Все тексты сообщений бота
│   ├── handlers/
│   │   ├── start.py            # /start → приветствие
│   │   ├── action.py           # Callback "Получить инструкцию"
│   │   ├── verification.py     # FSM: скриншот → карта → пересылка
│   │   └── admin.py            # Approve/Reject + /stats
│   ├── keyboards/
│   │   └── inline.py           # Все InlineKeyboardMarkup
│   ├── database/
│   │   ├── models.py           # CREATE TABLE + init_db()
│   │   └── queries.py          # CRUD-операции (async)
│   └── scheduler/
│       └── followups.py        # 3 волны фоллоу-апов (24ч, 3д, 10д)
├── traffic/                    # Standalone: парсинг + рассылка (Telethon)
├── data/                       # SQLite (создаётся автоматически)
├── .env.example
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```
