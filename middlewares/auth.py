"""Autentifikatsiya middleware — har bir yangilanishga DB session va User obyektini biriktiradi.

Yangi foydalanuvchi avtomatik 'client' (Mijoz) sifatida ro'yxatga olinadi.
Rolni faqat PM o'zgartira oladi (handlers/pm.py da).
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser
from sqlalchemy import select

from database.db import async_session_maker
from database.enums import Role
from database.models import User


class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        async with async_session_maker() as session:
            res = await session.execute(select(User).where(User.telegram_id == tg_user.id))
            user = res.scalar_one_or_none()

            if user is None:
                user = User(
                    telegram_id=tg_user.id,
                    full_name=tg_user.full_name,
                    username=tg_user.username,
                    role=Role.CLIENT.value,
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)

            data["session"] = session
            data["user"] = user
            return await handler(event, data)
