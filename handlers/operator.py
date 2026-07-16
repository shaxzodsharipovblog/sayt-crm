"""Operator handlerlari.

Ruxsat: Meta Ads lidlari bilan ishlaydi; status + MAJBURIY izoh qoldiradi.
QAT'IY QOIDA: izoh yozilmaguncha status o'zgarmaydi.
QAT'IY QOIDA: 'Ko'tarmadi' bo'lsa — eslatma vaqti so'raladi.
Hisobot ko'rish huquqi YO'Q.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums import LeadStatus, Role
from database.models import Lead, User
from keyboards.callbacks import LeadCB, ReminderCB
from keyboards.inline import lead_status_kb, reminder_kb
from middlewares.role_filter import RoleFilter
from services.notify import notify_pms
from states.states import LeadForm

router = Router(name="operator")
router.message.filter(RoleFilter(Role.OPERATOR))
router.callback_query.filter(RoleFilter(Role.OPERATOR))


@router.message(F.text.in_({"📞 Yangi lidlar", "🗂 Mening lidlarim"}))
async def show_leads(message: Message, session: AsyncSession, user: User) -> None:
    only_new = message.text == "📞 Yangi lidlar"
    stmt = select(Lead).where(Lead.operator_id == user.id)
    if only_new:
        stmt = stmt.where(Lead.status == LeadStatus.NEW.value)
    stmt = stmt.order_by(Lead.created_at.desc()).limit(15)

    leads = (await session.execute(stmt)).scalars().all()
    if not leads:
        await message.answer("Lidlar topilmadi.")
        return

    for lead in leads:
        await message.answer(
            f"📇 Lid <code>#{lead.id}</code>\n"
            f"👤 <b>{lead.full_name}</b>\n"
            f"📞 {lead.phone or '—'}\n"
            f"📢 Kampaniya: {lead.campaign or '—'}\n"
            f"📌 Holat: {LeadStatus(lead.status).label}"
            + (f"\n💬 Izoh: {lead.comment}" if lead.comment else ""),
            reply_markup=lead_status_kb(lead.id),
        )


@router.callback_query(LeadCB.filter(F.action == "set_status"))
async def choose_status(cb: CallbackQuery, callback_data: LeadCB, state: FSMContext,
                        session: AsyncSession, user: User) -> None:
    lead = await session.get(Lead, callback_data.lead_id)
    if not lead or lead.operator_id != user.id:
        await cb.answer("Bu lid sizga tegishli emas.", show_alert=True)
        return

    # Statusni vaqtincha FSM ga saqlaymiz — izoh yozilgach yozib qo'yamiz
    await state.update_data(lead_id=lead.id, status=callback_data.status)
    await state.set_state(LeadForm.waiting_comment)

    status_label = LeadStatus(callback_data.status).label
    await cb.message.answer(
        f"«{status_label}» tanlandi.\n\n"
        "💬 <b>Izoh yozing</b> (majburiy). Izohsiz status saqlanmaydi:"
    )
    await cb.answer()


@router.message(LeadForm.waiting_comment, F.text)
async def receive_comment(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    lead = await session.get(Lead, data["lead_id"])
    status = data["status"]

    if lead is None:
        await state.clear()
        await message.answer("⚠️ Bu lid topilmadi (o'chirilgan bo'lishi mumkin).")
        return

    if not message.text.strip():
        await message.answer("⚠️ Izoh bo'sh bo'lishi mumkin emas. Qayta yozing:")
        return

    lead.comment = message.text.strip()

    # "Ko'tarmadi" — eslatma vaqtini so'raymiz, statusni keyin yakunlaymiz
    if status == LeadStatus.NO_ANSWER.value:
        await state.update_data(comment=lead.comment)
        await state.set_state(LeadForm.waiting_reminder)
        await session.commit()
        await message.answer(
            "📵 Mijoz ko'tarmadi.\n<b>Qachon eslatib turay?</b>",
            reply_markup=reminder_kb(lead.id),
        )
        return

    # Boshqa statuslar — darhol saqlaymiz
    lead.status = status
    lead.updated_at = datetime.utcnow()
    await session.commit()
    await state.clear()

    await message.answer(f"✅ Saqlandi.\n📌 Holat: {LeadStatus(status).label}\n💬 Izoh: {lead.comment}")
    await notify_pms(
        message.bot, session,
        f"📞 Lid #{lead.id} yangilandi → {LeadStatus(status).label}\n👤 {lead.full_name}",
    )


@router.callback_query(ReminderCB.filter(), LeadForm.waiting_reminder)
async def set_reminder(cb: CallbackQuery, callback_data: ReminderCB, state: FSMContext,
                       session: AsyncSession) -> None:
    lead = await session.get(Lead, callback_data.lead_id)
    if lead is None:
        await state.clear()
        await cb.answer("Bu lid topilmadi (o'chirilgan bo'lishi mumkin).", show_alert=True)
        return
    lead.status = LeadStatus.NO_ANSWER.value
    lead.reminder_at = datetime.now() + timedelta(hours=callback_data.hours)
    lead.reminded = False
    lead.updated_at = datetime.utcnow()
    await session.commit()
    await state.clear()

    when = lead.reminder_at.strftime("%Y-%m-%d %H:%M")
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.message.answer(f"⏰ Eslatma o'rnatildi: <b>{when}</b> da sizga xabar beramiz.")
    await cb.answer("Eslatma o'rnatildi.")
