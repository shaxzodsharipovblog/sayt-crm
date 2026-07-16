"""Rol filtri — handlerni faqat ruxsat etilgan rollar uchun ochadi.

Bu XAVFSIZLIK QOIDASINING texnik amalga oshirilishi:
hisobot handlerlari faqat RoleFilter(Role.PM) bilan himoyalanadi.
"""
from __future__ import annotations

from aiogram.filters import BaseFilter
from aiogram.types import TelegramObject

from database.enums import Role
from database.models import User


class RoleFilter(BaseFilter):
    def __init__(self, *roles: Role):
        self.roles = {r.value for r in roles}

    async def __call__(self, event: TelegramObject, user: User) -> bool:
        return user is not None and user.role in self.roles
