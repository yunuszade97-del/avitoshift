from aiogram import Router
from aiogram.types import CallbackQuery

from bot.config import settings
from bot.database.queries import update_status
from bot.keyboards.inline import worked_shift_kb
from bot import texts

router = Router()


@router.callback_query(lambda c: c.data == "get_instruction")
async def on_get_instruction(callback: CallbackQuery) -> None:
    await update_status(callback.from_user.id, "clicked_link")
    await callback.message.answer(
        texts.INSTRUCTION.format(referral_link=settings.AVITO_REFERRAL_LINK),
        parse_mode="HTML",
        reply_markup=worked_shift_kb(),
    )
    await callback.answer()
