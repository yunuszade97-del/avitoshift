import random

from aiogram import Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import Message

from bot.database.queries import create_user, update_ab_variant
from bot.keyboards.inline import get_instruction_kb
from bot import texts

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject) -> None:
    # T-021: парсинг deep-link параметра источника
    source = "organic"
    if command.args and command.args.startswith("source_"):
        source = command.args.replace("source_", "", 1)

    await create_user(
        user_id=message.from_user.id,
        username=message.from_user.username or "",
        first_name=message.from_user.first_name or "",
        source=source,
    )

    # T-022: A/B тест — рандомный вариант приветствия (не перезаписывать повторный /start)
    variant = random.choice(list(texts.WELCOME_VARIANTS.keys()))
    await update_ab_variant(message.from_user.id, variant)
    welcome_text = texts.WELCOME_VARIANTS[variant]

    await message.answer(
        welcome_text,
        parse_mode="HTML",
        reply_markup=get_instruction_kb(),
    )
