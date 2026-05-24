# 🗺️ Avito Shift — Дорожная карта и задачи

> Декомпозиция проекта на атомарные задачи для AI-агента-исполнителя
> Каждая задача — самодостаточная единица работы с чёткими критериями приёмки

---

## Phase 1: MVP Bot 🤖
**Срок:** 1-2 вечера | **Приоритет:** 🔴 Критический
**Цель:** Рабочая воронка от `/start` до выплаты

---

### Sprint 1.1 — Фундамент ✅ DONE

- [x] **T-001: Инициализация проекта**
  - Создать структуру папок согласно дереву из `implementation_plan.md`
  - Создать `requirements.txt`, `.env.example`, `__init__.py` файлы
  - **Зависимости:** нет
  - **Критерий:** Все папки и файлы-заглушки созданы

- [x] **T-002: Конфигурация (`bot/config.py`)**
  - Загрузка `.env` через `python-dotenv`
  - Переменные: `BOT_TOKEN`, `ADMIN_ID`, `AVITO_REFERRAL_LINK`, `DB_PATH`
  - Валидация: ошибка при старте если `BOT_TOKEN` или `ADMIN_ID` пусты
  - **Зависимости:** T-001
  - **Критерий:** `from bot.config import settings` работает без ошибок

- [x] **T-003: База данных (`bot/database/`)**
  - `models.py`: функция `init_db()` — создание таблицы `users` (схема из плана)
  - `queries.py`: CRUD-функции — `create_user`, `get_user`, `update_status`, `update_card`, `update_screenshot`, `get_users_for_followup`, `get_stats`, `update_last_ping`
  - Все функции — async (aiosqlite)
  - **Зависимости:** T-001
  - **Критерий:** `asyncio.run(init_db())` создаёт `data/bot.db` с правильной схемой

- [x] **T-004: Тексты сообщений (`bot/texts.py`)**
  - Все строки бота в одном файле (константы)
  - Ключи: `WELCOME`, `INSTRUCTION`, `VERIFICATION_ASK_SCREENSHOT`, `VERIFICATION_ASK_CARD`, `VERIFICATION_SUBMITTED`, `ADMIN_NEW_REQUEST`, `APPROVED`, `REJECTED`, `FOLLOWUP_24H`, `FOLLOWUP_3D`, `FOLLOWUP_10D`, `STATS_TEMPLATE`
  - Тексты с emoji и форматированием (Markdown/HTML)
  - **Зависимости:** нет
  - **Критерий:** Все ключи определены, текст соответствует PRD

- [x] **T-005: Клавиатуры (`bot/keyboards/inline.py`)**
  - `get_instruction_kb()` — кнопка «Получить инструкцию 📋»
  - `worked_shift_kb()` — кнопка «Я отработал смену ✅»
  - `admin_verify_kb(user_id)` — кнопки [✅ Одобрить] [❌ Отклонить]
  - `retry_screenshot_kb()` — кнопка «Отправить заново 🔄»
  - Все callback_data с чёткими префиксами
  - **Зависимости:** нет
  - **Критерий:** Каждая функция возвращает InlineKeyboardMarkup

---

### Sprint 1.2 — Основная воронка ✅ DONE

- [x] **T-006: Handler `/start` (`bot/handlers/start.py`)**
  - Обработка команды `/start`
  - Создание пользователя в БД (или обновление если уже есть)
  - Отправка `WELCOME` + клавиатура `get_instruction_kb()`
  - **Зависимости:** T-002, T-003, T-004, T-005
  - **Критерий:** `/start` → приветствие с кнопкой, пользователь в БД со статусом `new`

- [x] **T-007: Handler инструкции (`bot/handlers/action.py`)**
  - Callback `get_instruction`
  - Отправка реф. ссылки из конфига + пошаговая инструкция
  - Обновление статуса → `clicked_link`
  - Кнопка «Я отработал смену ✅»
  - **Зависимости:** T-006
  - **Критерий:** Нажатие кнопки → инструкция + ссылка, статус обновлён

- [x] **T-008: Handler верификации (`bot/handlers/verification.py`)**
  - FSM с двумя состояниями: `waiting_screenshot`, `waiting_card`
  - Callback `worked_shift` → переход в `waiting_screenshot`
  - Получение фото → сохранение file_id → переход в `waiting_card`
  - Получение текста → валидация (не пустой) → сохранение карты
  - Пересылка скриншота + данных админу с inline-кнопками
  - Обновление статуса → `screenshot_sent`
  - Обработка `/cancel` для выхода из FSM
  - **Зависимости:** T-006, T-007
  - **Критерий:** Полный путь фото→карта→пересылка админу работает

- [x] **T-009: Handler админа (`bot/handlers/admin.py`)**
  - Callback `approve_{user_id}` → статус `paid`, уведомление юзеру
  - Callback `reject_{user_id}` → статус `rejected`, уведомление с кнопкой «Попробовать ещё»
  - Команда `/stats` — только для ADMIN_ID
  - Формат статистики: кол-во по каждому статусу + конверсии
  - **Зависимости:** T-008
  - **Критерий:** Approve/Reject меняют статус, юзер получает уведомление, /stats показывает данные

- [x] **T-010: Entry point (`bot/main.py`)**
  - Инициализация Bot + Dispatcher
  - Регистрация всех роутеров
  - `init_db()` при старте
  - Logging (INFO level)
  - Graceful shutdown
  - **Зависимости:** T-006, T-007, T-008, T-009
  - **Критерий:** `python -m bot.main` запускает бота, все хендлеры работают

---

### Sprint 1.3 — Фоллоу-апы ✅ DONE

- [x] **T-011: Планировщик фоллоу-апов (`bot/scheduler/followups.py`)**
  - AsyncIOScheduler с interval-задачей (каждый час)
  - 3 волны: 24ч, 3 дня, 10 дней (логика из `implementation_plan.md`)
  - Запрос в БД → фильтр по `ping_count` и `join_date`
  - Отправка сообщений с try/except (TelegramForbiddenError → пометить `blocked`)
  - Обновление `ping_count` и `last_ping_date`
  - Пауза 0.5с между отправками (rate-limit)
  - **Зависимости:** T-003, T-004, T-010
  - **Критерий:** Планировщик стартует с ботом, корректно выбирает юзеров, отправляет сообщения

- [x] **T-012: Интеграция планировщика в main.py**
  - Запуск scheduler в `on_startup`
  - Остановка в `on_shutdown`
  - **Зависимости:** T-010, T-011
  - **Критерий:** Scheduler работает в фоне параллельно с ботом

---

### Sprint 1.4 — Инфраструктура ✅ DONE

- [x] **T-013: Dockerfile**
  - Base: `python:3.12-slim`
  - Установка зависимостей
  - `CMD ["python", "-m", "bot.main"]`
  - **Зависимости:** T-010
  - **Критерий:** `docker build -t avito-shift .` проходит без ошибок

- [x] **T-014: docker-compose.yml**
  - Сервис `bot` с volume `./data:/app/data`
  - Restart: `unless-stopped`
  - env_file: `.env`
  - **Зависимости:** T-013
  - **Критерий:** `docker-compose up -d` запускает бота

- [x] **T-015: README.md**
  - Описание проекта
  - Быстрый старт (локально + Docker)
  - Команды бота
  - Структура проекта
  - **Зависимости:** T-014
  - **Критерий:** Новый разработчик может запустить бота по README

---

## Phase 2: Traffic Module 📡 ✅ DONE
**Срок:** 1 вечер | **Приоритет:** 🟡 Высокий
**Цель:** Автоматизация привлечения трафика

---

- [x] **T-016: Parser конфиг (`traffic/config.py`)**
  - Настройки: `CHATS_TO_PARSE`, `PARSE_DELAY`, `MAX_USERS_PER_CHAT`, `ACTIVITY_DAYS`
  - Загрузка из `.env` (TELETHON_API_ID, TELETHON_API_HASH)
  - **Зависимости:** Phase 1 завершён
  - **Критерий:** Конфиг загружается без ошибок

- [x] **T-017: Parser (`traffic/parser.py`)**
  - Telethon: подключение через .session файл
  - Итерация по списку чатов → сбор участников
  - Фильтр: активность за последние N дней
  - Дедупликация user_id
  - Вывод: `data/parsed_users.csv`
  - Настраиваемые задержки + логирование
  - **Зависимости:** T-016
  - **Критерий:** Скрипт собирает user_id из тестового чата в CSV

- [x] **T-018: Sender (`traffic/sender.py`)**
  - Чтение `parsed_users.csv`
  - Ротация .session файлов из папки `accounts/`
  - Рассылка текстового сообщения (из конфига)
  - Задержки 30-90 сек + лимит 30 msg/day/account
  - Лог: `data/send_log.csv` (user_id, status, timestamp, account_used)
  - Обработка FloodWait, PeerFlood
  - **Зависимости:** T-017
  - **Критерий:** Отправка тестовому юзеру проходит, лог записывается

---

## Phase 3: Оптимизация 🚀 ✅ DONE
**Срок:** по необходимости | **Приоритет:** 🟢 Средний
**Цель:** Масштабирование и аналитика

---

- [x] **T-019: Команда `/export` для админа**
  - Выгрузка всех пользователей в CSV-файл
  - Отправка файлом в чат админу
  - **Зависимости:** T-009

- [x] **T-020: Команда `/broadcast` для админа**
  - Рассылка произвольного сообщения всем active-юзерам
  - Подтверждение перед отправкой
  - Прогресс-бар / счётчик
  - **Зависимости:** T-009

- [x] **T-021: Трекинг источника трафика**
  - Deep-link: `/start source_parser`, `/start source_reels`
  - Сохранение source в БД
  - Статистика конверсий по источникам в `/stats`
  - **Зависимости:** T-006

- [x] **T-022: A/B тесты текстов**
  - Рандомизация текстов приветствия (2-3 варианта)
  - Трекинг конверсии каждого варианта
  - **Зависимости:** T-021

---

## Диаграмма зависимостей

```mermaid
graph TD
    T001["T-001: Инициализация"] --> T002["T-002: Конфиг"]
    T001 --> T003["T-003: БД"]
    T001 --> T004["T-004: Тексты"]
    T001 --> T005["T-005: Клавиатуры"]

    T002 --> T006["T-006: /start"]
    T003 --> T006
    T004 --> T006
    T005 --> T006

    T006 --> T007["T-007: Инструкция"]
    T007 --> T008["T-008: Верификация"]
    T008 --> T009["T-009: Админ"]

    T006 --> T010["T-010: main.py"]
    T007 --> T010
    T008 --> T010
    T009 --> T010

    T003 --> T011["T-011: Фоллоу-апы"]
    T004 --> T011
    T010 --> T012["T-012: Интеграция scheduler"]
    T011 --> T012

    T010 --> T013["T-013: Dockerfile"]
    T013 --> T014["T-014: docker-compose"]
    T014 --> T015["T-015: README"]

    T015 --> T016["T-016: Traffic конфиг"]
    T016 --> T017["T-017: Parser"]
    T017 --> T018["T-018: Sender"]

    T009 --> T019["T-019: /export"]
    T009 --> T020["T-020: /broadcast"]
    T006 --> T021["T-021: Deep-link"]
    T021 --> T022["T-022: A/B тесты"]

    style T001 fill:#4CAF50,color:#fff
    style T010 fill:#FF9800,color:#fff
    style T014 fill:#2196F3,color:#fff
    style T018 fill:#9C27B0,color:#fff
```
