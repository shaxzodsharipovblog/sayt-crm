"""Rolga qarab asosiy menyu (Reply) klaviaturalari."""
from __future__ import annotations

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder

from database.enums import Role


def main_menu(role: str) -> ReplyKeyboardMarkup:
    b = ReplyKeyboardBuilder()
    if role == Role.CLIENT.value:
        b.button(text="✍️ Yangi murojaat")
        b.button(text="📋 Mening vazifalarim")
    elif role == Role.DEVELOPER.value:
        b.button(text="📋 Vazifalarim")
        b.button(text="📁 Loyihalarim")
    elif role == Role.OPERATOR.value:
        b.button(text="📞 Yangi lidlar")
        b.button(text="🗂 Mening lidlarim")
    elif role == Role.PM.value:
        b.button(text="📊 Hisobot olish")
        b.button(text="📁 Loyihalar")
        b.button(text="👥 Xodimlar")
    b.adjust(2)
    return b.as_markup(resize_keyboard=True)
