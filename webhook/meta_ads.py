"""Meta Ads Lead webhook (FastAPI).

- GET  /webhook/meta  -> Meta tasdiqlash (hub.challenge)
- POST /webhook/meta  -> yangi lid keladi -> DB ga yoziladi ->
                         eng kam yuklangan operatorga biriktiriladi -> xabar yuboriladi

Ishga tushirish (alohida jarayon):
    uvicorn webhook.meta_ads:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from fastapi import FastAPI, Request, Response
from sqlalchemy import func, select

from config import settings
from database.db import async_session_maker
from database.enums import LeadStatus, Role
from database.models import Lead, User
from keyboards.inline import lead_status_kb
from webhook import shared

logger = logging.getLogger("webhook")
app = FastAPI(title="Sayt Xizmati — Meta Ads Webhook")


def get_bot() -> Bot:
    """main.py bilan bitta jarayonda bo'lsa — o'sha botni, aks holda yangisini beradi."""
    if shared.bot is not None:
        return shared.bot
    return Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))


# ---------- 1) Meta tasdiqlash (verification) ----------
@app.get("/webhook/meta")
async def verify(request: Request) -> Response:
    params = request.query_params
    if params.get("hub.mode") == "subscribe" and params.get("hub.verify_token") == settings.meta_verify_token:
        return Response(content=params.get("hub.challenge", ""), media_type="text/plain")
    return Response(content="Verification failed", status_code=403)


# ---------- 2) Yangi lidni qabul qilish ----------
@app.post("/webhook/meta")
async def receive_lead(request: Request) -> dict:
    payload = await request.json()
    lead_data = _extract_lead(payload)
    if not lead_data:
        return {"status": "ignored"}

    async with async_session_maker() as session:
        operator = await _pick_operator(session)

        lead = Lead(
            full_name=lead_data["full_name"],
            phone=lead_data.get("phone"),
            campaign=lead_data.get("campaign"),
            source="meta_ads",
            operator_id=operator.id if operator else None,
            status=LeadStatus.NEW.value,
        )
        session.add(lead)
        await session.commit()
        await session.refresh(lead)

        if operator:
            bot = get_bot()
            try:
                await bot.send_message(
                    operator.telegram_id,
                    f"🆕 <b>Yangi lid (Meta Ads)</b>\n\n"
                    f"📇 #{lead.id}\n"
                    f"👤 <b>{lead.full_name}</b>\n"
                    f"📞 {lead.phone or '—'}\n"
                    f"📢 Kampaniya: {lead.campaign or '—'}\n\n"
                    "Qo'ng'iroq qilib, holatni yangilang 👇",
                    reply_markup=lead_status_kb(lead.id),
                )
            except Exception as e:  # noqa: BLE001
                logger.warning("Operatorga xabar yuborilmadi: %s", e)

    return {"status": "ok", "lead_id": lead.id}


def _extract_lead(payload: dict) -> dict | None:
    """Meta payloadidan (yoki oddiy test JSON dan) lid maydonlarini ajratadi.

    Sodda test uchun: {"full_name": "...", "phone": "...", "campaign": "..."}
    Haqiqiy Meta 'field_data' massivi bilan keladi — quyida ikkalasi ham qo'llab-quvvatlanadi.
    """
    if "full_name" in payload:  # oddiy/test formati
        return payload

    try:
        entry = payload["entry"][0]["changes"][0]["value"]
        fields = {f["name"]: f["values"][0] for f in entry.get("field_data", [])}
        return {
            "full_name": fields.get("full_name") or fields.get("name", "Noma'lum"),
            "phone": fields.get("phone_number") or fields.get("phone"),
            "campaign": entry.get("campaign_name") or entry.get("ad_name"),
        }
    except (KeyError, IndexError, TypeError):
        return None


async def _pick_operator(session) -> User | None:
    """Eng kam faol lidga ega operatorni tanlaydi (yuklamani muvozanatlash)."""
    load = func.count(Lead.id)
    stmt = (
        select(User, load)
        .outerjoin(
            Lead,
            (Lead.operator_id == User.id) & (Lead.status.in_([LeadStatus.NEW.value, LeadStatus.THINKING.value, LeadStatus.NO_ANSWER.value])),
        )
        .where(User.role == Role.OPERATOR.value, User.is_active.is_(True))
        .group_by(User.id)
        .order_by(load.asc())
        .limit(1)
    )
    row = (await session.execute(stmt)).first()
    return row[0] if row else None
