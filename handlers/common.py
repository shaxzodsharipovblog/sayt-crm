"""Umumiy handlerlar: /start, rolni aniqlash, asosiy menyu."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from database.enums import Role
from database.models import User
from keyboards.reply import main_menu

router = Router(name="common")


_REPORT_KEYWORDS = {"📊 hisobot olish", "hisobot", "report", "statistika"}


@router.message(CommandStart())
async def cmd_start(message: Message, user: User) -> None:
    role_label = Role(user.role).label
    text = (
        f"Assalomu alaykum, <b>{user.full_name}</b>!\n\n"
        f"Sizning rolingiz: <b>{role_label}</b>\n\n"
        "Quyidagi menyudan foydalaning 👇"
    )
    await message.answer(text, reply_markup=main_menu(user.role))


@router.message(F.text.func(lambda t: t and t.lower().strip() in _REPORT_KEYWORDS))
async def deny_reports_for_non_pm(message: Message, user: User) -> None:
    """XAVFSIZLIK: PM bo'lmagan foydalanuvchi hisobot so'rasa — rad etamiz.

    (PM router avvalroq ulanadi va RoleFilter(PM) bilan bu so'rovni ushlab qoladi,
     bu handlerga faqat PM bo'lmaganlar tushadi.)
    """
    await message.answer(
        "⛔️ <b>Ruxsat yo'q.</b>\n"
        "Hisobotlarni faqat Proyekt Menejer (PM) ko'ra oladi."
    )
