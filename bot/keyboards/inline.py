from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_instruction_kb() -> InlineKeyboardMarkup:
    """Кнопка 'Получить инструкцию' — после /start."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Получить инструкцию 📋", callback_data="get_instruction")
    return builder.as_markup()


def worked_shift_kb() -> InlineKeyboardMarkup:
    """Кнопка 'Я вышел на смену' — после инструкции."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Я вышел на смену ✅", callback_data="worked_shift")
    return builder.as_markup()
