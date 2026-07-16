"""Operator eslatmalari — 'Ko'tarmadi' lidlar uchun vaqti kelganda xabar yuboradi."""
from __future__ import annotations

from datetime import datetime

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from database.db import async_session_maker
from database.enums import LeadStatus
from database.models import Lead, User


async def check_reminders(bot: Bot) -> None:
    """Har daqiqada ishlaydi: muddati yetgan eslatmalarni operatorga yuboradi."""
    now = datetime.now()
    async with async_session_maker() as session:
        res = await session.execute(
            select(Lead).where(
                Lead.status == LeadStatus.NO_ANSWER.value,
                Lead.reminded.is_(False),
                Lead.reminder_at.is_not(None),
                Lead.reminder_at <= now,
            )
        )
        for lead in res.scalars():
            operator = await session.get(User, lead.operator_id) if lead.operator_id else None
            if operator:
                try:
                    await bot.send_message(
                        operator.telegram_id,
                        f"⏰ <b>Eslatma!</b>\n\n"
                        f"📇 Lid #{lead.id} — <b>{lead.full_name}</b>\n"
                        f"📞 {lead.phone or '—'}\n"
                        f"💬 Oldingi izoh: {lead.comment or '—'}\n\n"
                        "Iltimos, mijoz bilan qayta bog'laning.",
                    )
                except Exception:
                    pass
            lead.reminded = True
        await session.commit()


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    scheduler.add_job(check_reminders, "interval", minutes=1, args=[bot])
    return scheduler
