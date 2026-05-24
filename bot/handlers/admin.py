import asyncio
import csv
import io
from datetime import datetime

from aiogram import Router
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message

from bot.config import settings
from bot.database import queries
from bot import texts

router = Router()


# ── T-020: FSM для broadcast ─────────────────────────────────────────────────

class BroadcastStates(StatesGroup):
    waiting_confirmation = State()


# ── /stats ────────────────────────────────────────────────────────────────────

@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if message.from_user.id != settings.ADMIN_ID:
        return

    stats = await queries.get_stats()
    text = texts.STATS_TEMPLATE.format(**stats)

    # T-021: разбивка по источникам
    source_stats = await queries.get_source_stats()
    if source_stats:
        source_lines = "\n".join(f"  • {src}: {cnt}" for src, cnt in source_stats.items())
        text += texts.STATS_SOURCE_LINE.format(sources=source_lines)

    # T-022: A/B статистика
    ab_rows = await queries.get_ab_stats()
    if ab_rows:
        # Агрегируем: вариант → {total, completed}
        ab: dict[str, dict] = {}
        for row in ab_rows:
            v = row["variant"]
            if v not in ab:
                ab[v] = {"total": 0, "completed": 0}
            ab[v]["total"] += row["count"]
            if row["status"] == "completed":
                ab[v]["completed"] += row["count"]

        ab_lines = []
        for v in sorted(ab.keys()):
            total = ab[v]["total"]
            completed = ab[v]["completed"]
            pct = round(completed / total * 100, 1) if total else 0.0
            ab_lines.append(f"  Вариант {v}: {total} юзеров → {completed} смен ({pct}%)")

        text += "\n\n🧪 <b>A/B тесты:</b>\n" + "\n".join(ab_lines)

    await message.answer(text, parse_mode="HTML")


# ── T-019: /export ────────────────────────────────────────────────────────────

@router.message(Command("export"))
async def cmd_export(message: Message) -> None:
    if message.from_user.id != settings.ADMIN_ID:
        return

    users = await queries.get_all_users()
    if not users:
        await message.answer("📭 База пуста.")
        return

    output = io.StringIO()
    fieldnames = [
        "user_id", "username", "first_name", "status",
        "join_date", "ping_count", "source",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(users)

    filename = f"users_export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    file = BufferedInputFile(
        output.getvalue().encode("utf-8"),
        filename=filename,
    )

    await message.answer_document(file, caption=f"📊 Экспорт: {len(users)} пользователей")


# ── T-020: /broadcast ─────────────────────────────────────────────────────────

@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext) -> None:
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
async def on_broadcast_confirm(message: Message, state: FSMContext) -> None:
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
