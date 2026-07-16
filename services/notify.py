"""Foydalanuvchilarga (Dasturchi/PM/Operator) xabar yuborish yordamchilari."""
from __future__ import annotations

from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums import Role
from database.models import User


async def notify_user(bot: Bot, session: AsyncSession, user_id: int, text: str, **kw) -> None:
    """DB dagi ichki user.id bo'yicha xabar yuboradi."""
    user = await session.get(User, user_id)
    if user:
        try:
            await bot.send_message(user.telegram_id, text, **kw)
        except Exception:  # foydalanuvchi botni bloklagan bo'lishi mumkin
            pass


async def notify_pms(bot: Bot, session: AsyncSession, text: str, **kw) -> None:
    """Barcha PM larga nusxa yuboradi (vazifa/lid haqida ogohlantirish)."""
    res = await session.execute(select(User).where(User.role == Role.PM.value))
    for pm in res.scalars():
        try:
            await bot.send_message(pm.telegram_id, text, **kw)
        except Exception:
            pass
