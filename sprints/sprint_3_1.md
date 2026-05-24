# 🚀 Sprint 3.1 — Оптимизация (Phase 3, финал)

> **Статус:** ACTIVE
> **Задачи:** T-019, T-020, T-021, T-022
> **Ожидаемое время:** 1.5-2 часа
> **Результат:** Расширенная админка + аналитика трафика + A/B тесты
> **Прогресс проекта:** 18/22 задач выполнено | Phase 1 ✅ Phase 2 ✅

---

## Контекст

Ты — AI-разработчик проекта **Avito Shift**.

Прочитай `CLAUDE.md` — там архитектура, стек, правила.

**Что уже готово:**
- Phase 1 ✅ — Полный MVP бот: воронка, FSM, админ, фоллоу-апы, Docker
- Phase 2 ✅ — Модуль трафика: парсер + рассыльщик (standalone Telethon-скрипты)

**Что сейчас делаем — финальная полировка:**
- T-019: `/export` — выгрузка юзеров в CSV
- T-020: `/broadcast` — массовая рассылка
- T-021: Deep-link трекинг источников
- T-022: A/B тесты текстов приветствия

---

## Задача T-019: Команда `/export` (`bot/handlers/admin.py`)

### Что сделать
Админ-команда для выгрузки всех пользователей в CSV-файл и отправки в чат.

### Требования

1. Добавить в `bot/handlers/admin.py` хендлер команды `/export`
2. Только для `ADMIN_ID` (как `/stats`)
3. Новая функция в `bot/database/queries.py`:
   ```python
   async def get_all_users() -> list[dict]:
       """SELECT * FROM users ORDER BY join_date DESC."""
   ```
4. Генерация CSV в памяти (не на диск):
   - Колонки: `user_id, username, first_name, status, join_date, ping_count, card_number, source`
   - Использовать `io.StringIO` + `csv.DictWriter`
5. Отправка как `BufferedInputFile` (aiogram) с именем `users_export_{date}.csv`

### Код (ориентир)

```python
import csv
import io
from datetime import datetime
from aiogram.types import BufferedInputFile

@router.message(Command("export"))
async def cmd_export(message: Message):
    if message.from_user.id != settings.ADMIN_ID:
        return

    users = await queries.get_all_users()
    if not users:
        await message.answer("📭 База пуста.")
        return

    output = io.StringIO()
    fieldnames = ["user_id", "username", "first_name", "status", "join_date", "ping_count", "card_number", "source"]
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(users)

    filename = f"users_export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    file = BufferedInputFile(
        output.getvalue().encode("utf-8"),
        filename=filename,
    )

    await message.answer_document(file, caption=f"📊 Экспорт: {len(users)} пользователей")
```

### Проверка
- `/export` от админа → CSV-файл в чат
- `/export` от не-админа → игнор
- Пустая БД → «База пуста»

---

## Задача T-020: Команда `/broadcast` (`bot/handlers/admin.py`)

### Что сделать
Команда для массовой рассылки произвольного сообщения всем активным юзерам.

### Требования

1. Формат: `/broadcast Текст сообщения`
2. Только для `ADMIN_ID`
3. Подтверждение перед отправкой: «Отправить N пользователям? Напиши ДА для подтверждения»
4. Новая функция в `bot/database/queries.py`:
   ```python
   async def get_active_user_ids() -> list[int]:
       """SELECT user_id FROM users WHERE status NOT IN ('blocked')."""
   ```
5. Рассылка с прогрессом: каждые 10 сообщений → обновление счётчика
6. `TelegramForbiddenError` → `update_status(uid, "blocked")`, не прерывать
7. Итог: «✅ Отправлено: X | ❌ Ошибок: Y | 🚫 Заблокировали: Z»

### FSM-подход

Используй FSM для двухшагового flow (broadcast → подтверждение):

```python
from aiogram.fsm.state import State, StatesGroup

class BroadcastStates(StatesGroup):
    waiting_confirmation = State()

@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext):
    if message.from_user.id != settings.ADMIN_ID:
        return

    text = message.text.replace("/broadcast", "", 1).strip()
    if not text:
        await message.answer("Использование: /broadcast Текст сообщения")
        return

    user_ids = await queries.get_active_user_ids()
    await state.update_data(broadcast_text=text, user_ids=user_ids)
    await state.set_state(BroadcastStates.waiting_confirmation)
    await message.answer(
        f"📢 Рассылка для {len(user_ids)} пользователей.\n\n"
        f"Текст:\n{text}\n\n"
        f"Напиши <b>ДА</b> для подтверждения или /cancel для отмены.",
        parse_mode="HTML",
    )

@router.message(BroadcastStates.waiting_confirmation)
async def on_broadcast_confirm(message: Message, state: FSMContext):
    if message.text.strip().upper() != "ДА":
        await state.clear()
        await message.answer("❌ Рассылка отменена.")
        return

    data = await state.get_data()
    await state.clear()

    text = data["broadcast_text"]
    user_ids = data["user_ids"]
    sent = 0
    errors = 0
    blocked = 0

    status_msg = await message.answer(f"📤 Отправка... 0/{len(user_ids)}")

    for i, uid in enumerate(user_ids, 1):
        try:
            await message.bot.send_message(uid, text, parse_mode="HTML")
            sent += 1
        except TelegramForbiddenError:
            await queries.update_status(uid, "blocked")
            blocked += 1
        except Exception:
            errors += 1

        if i % 10 == 0:
            await status_msg.edit_text(f"📤 Отправка... {i}/{len(user_ids)}")

        await asyncio.sleep(0.05)

    await status_msg.edit_text(
        f"✅ Рассылка завершена!\n\n"
        f"📨 Отправлено: {sent}\n"
        f"❌ Ошибок: {errors}\n"
        f"🚫 Заблокировали: {blocked}"
    )
```

### Добавить импорты

В `admin.py` добавить:
- `import asyncio`
- `from aiogram.fsm.context import FSMContext`
- `from aiogram.exceptions import TelegramForbiddenError`

### Проверка
- `/broadcast Привет!` → подтверждение «Отправить N пользователям?»
- `ДА` → рассылка с прогрессом → итоговый отчёт
- Любой другой текст → «Рассылка отменена»
- `/broadcast` без текста → подсказка
- Не-админ → игнор

---

## Задача T-021: Deep-link трекинг источников

### Что сделать
Трекинг откуда пришёл пользователь через параметр deep-link в `/start`.

### Требования

1. Изменить хендлер `/start` в `bot/handlers/start.py`:
   - Парсить deep-link параметр: `/start source_parser` → source = `parser`
   - Передавать в `create_user(..., source=source)`

2. Формат deep-link: `/start {source}`
   - `source_parser` → `"parser"`
   - `source_reels` → `"reels"`
   - `source_manual` → `"manual"`
   - Без параметра → `"organic"`

3. Обновить `/stats` — добавить разбивку по источникам

### Изменения в `start.py`

```python
from aiogram.filters import CommandStart, CommandObject

@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject):
    # Парсинг deep-link
    source = "organic"
    if command.args and command.args.startswith("source_"):
        source = command.args.replace("source_", "", 1)

    await create_user(
        user_id=message.from_user.id,
        username=message.from_user.username or "",
        first_name=message.from_user.first_name or "",
        source=source,
    )
    await message.answer(
        texts.WELCOME, parse_mode="HTML",
        reply_markup=get_instruction_kb(),
    )
```

### Новая функция в `queries.py`

```python
async def get_source_stats() -> dict[str, int]:
    """SELECT source, COUNT(*) FROM users GROUP BY source."""
    async with aiosqlite.connect(settings.DB_PATH) as db:
        async with db.execute(
            "SELECT source, COUNT(*) FROM users GROUP BY source"
        ) as cursor:
            rows = await cursor.fetchall()
    return {row[0]: row[1] for row in rows}
```

### Обновить `/stats` в `admin.py`

Добавить после основной статистики:
```python
source_stats = await queries.get_source_stats()
source_lines = "\n".join(f"  • {src}: {cnt}" for src, cnt in source_stats.items())
# Добавить к ответу:
# f"\n📡 Источники:\n{source_lines}"
```

### Добавить новый текст в `texts.py`

```python
STATS_SOURCE_LINE = "\n📡 <b>Источники трафика:</b>\n{sources}"
```

### Проверка
- `https://t.me/BOT?start=source_parser` → в БД source=`parser`
- `https://t.me/BOT?start=source_reels` → source=`reels`
- Обычный `/start` → source=`organic`
- `/stats` → показывает разбивку по источникам

---

## Задача T-022: A/B тесты текстов приветствия

### Что сделать
Рандомизация текста приветствия + трекинг конверсии по вариантам.

### Требования

1. Добавить в `bot/texts.py` варианты приветствия:

```python
WELCOME_VARIANTS = {
    "A": """
🔥 <b>Заработай за выходные до 2000 ₽!</b>

1000 ₽ от Авито за первую смену
+ 1000 ₽ лично от меня как бонус 💰

Без опыта, без вложений — просто выбери удобную смену на 4 часа.

👇 Жми кнопку, чтобы получить инструкцию:
""",
    "B": """
💰 <b>2000 ₽ за 4 часа работы — без опыта!</b>

Авито платит 1000 ₽ за первую смену.
Я добавлю ещё 1000 ₽ из своего кармана.

Курьер, сборщик, кладовщик — выбери что нравится.

👇 Нажми, чтобы узнать как:
""",
    "C": """
⏰ <b>Есть 4 свободных часа на выходных?</b>

Заработай 2000 ₽:
— Зарегистрируйся на Авито Подработка
— Выйди на одну смену
— Получи 1000 ₽ от Авито + 1000 ₽ бонус от меня

👇 Подробная инструкция по кнопке:
""",
}
```

2. Добавить поле `ab_variant` в таблицу `users`:
   - Новая миграция в `models.py`: `ALTER TABLE users ADD COLUMN ab_variant TEXT DEFAULT NULL`
   - Выполнять при `init_db()` (с try/except для уже существующего столбца)

3. При `/start` — рандомный выбор варианта:
```python
import random

variant = random.choice(list(texts.WELCOME_VARIANTS.keys()))
welcome_text = texts.WELCOME_VARIANTS[variant]
# Сохранить variant в БД
await queries.update_ab_variant(user_id, variant)
```

4. Новые функции в `queries.py`:
```python
async def update_ab_variant(user_id: int, variant: str) -> None:
    """UPDATE ab_variant WHERE user_id = ?."""

async def get_ab_stats() -> list[dict]:
    """
    SELECT ab_variant, status, COUNT(*)
    FROM users WHERE ab_variant IS NOT NULL
    GROUP BY ab_variant, status
    """
```

5. Добавить в `/stats` секцию A/B:
```
🧪 A/B тесты:
  Вариант A: 30 юзеров → 5 скриншотов (16.7%)
  Вариант B: 28 юзеров → 8 скриншотов (28.6%)
  Вариант C: 32 юзеров → 3 скриншота (9.4%)
```

### Проверка
- `/start` → получаем один из трёх вариантов текста
- В БД записан `ab_variant` (A/B/C)
- `/stats` → секция A/B с конверсиями
- Повторный `/start` → тот же вариант (не перезаписывать если уже есть)

---

## Порядок выполнения

```
T-019 (/export)     ── независимый
T-020 (/broadcast)  ── независимый
T-021 (deep-links)  ── независимый
T-022 (A/B тесты)   ── зависит от T-021 (оба меняют start.py)
```

T-019, T-020, T-021 можно параллельно. T-022 после T-021 (оба трогают `start.py`).

---

## Финальная проверка спринта

```bash
# 1. /export работает
python -c "from bot.database.queries import get_all_users; print('Export query OK')"

# 2. /broadcast FSM
python -c "from bot.handlers.admin import BroadcastStates; print('Broadcast FSM OK')"

# 3. Deep-link
python -c "from bot.database.queries import get_source_stats; print('Source stats OK')"

# 4. A/B тесты
python -c "from bot.texts import WELCOME_VARIANTS; print(f'A/B: {len(WELCOME_VARIANTS)} variants OK')"

# 5. Бот стартует
python -m bot.main
```

Все 5 проверок пройдены → **ПРОЕКТ ПОЛНОСТЬЮ ЗАВЕРШЁН! 🎉**

Обнови `task.md`: пометь T-019 — T-022 как `[x]`. Все 22/22 задач выполнены.
