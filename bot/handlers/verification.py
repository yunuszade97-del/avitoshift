from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database import queries
from bot import texts

router = Router()


@router.callback_query(lambda c: c.data == "worked_shift")
async def on_worked_shift(callback: CallbackQuery, state: FSMContext) -> None:
    """Пользователь нажал 'Я вышел на смену' — обновляем статус и отправляем гайд."""
    await queries.update_status(callback.from_user.id, "completed")
    await callback.message.answer(texts.SHIFT_COMPLETED_GUIDE, parse_mode="HTML")
    await callback.answer()


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Действие отменено.")
