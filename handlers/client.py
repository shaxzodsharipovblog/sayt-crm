"""Mijoz (Client) handlerlari.

Ruxsat: faqat o'z murojaatini yozadi va o'z vazifalari holatini ko'radi.
Workflow: matn -> AI turkumlaydi -> loyiha mas'uli aniqlanadi ->
          vazifa yaratiladi -> Dasturchiga yo'naltiriladi -> PMga nusxa.
"""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai.core import classify_task
from database.enums import Role, TaskCategory, TaskStatus
from database.models import Project, Task, User
from keyboards.inline import task_actions_kb
from middlewares.role_filter import RoleFilter
from services.notify import notify_pms, notify_user
from states.states import ClientForm

router = Router(name="client")
# Butun router faqat Mijoz uchun
router.message.filter(RoleFilter(Role.CLIENT))


@router.message(F.text == "✍️ Yangi murojaat")
async def new_request(message: Message, state: FSMContext, session: AsyncSession, user: User) -> None:
    res = await session.execute(
        select(Project).where(Project.client_id == user.id, Project.is_active.is_(True))
    )
    project = res.scalars().first()

    if project is None:
        # Hali hech qanday loyihaga bog'lanmagan — avval maxsus kod so'raymiz
        await state.set_state(ClientForm.waiting_access_code)
        await message.answer(
            "🔑 Loyihangiz uchun berilgan <b>maxsus kodni</b> kiriting.\n"
            "<i>Kodni Proyekt Menejerdan olishingiz mumkin.</i>"
        )
        return

    await state.set_state(ClientForm.waiting_message)
    await message.answer(
        "Muammo yoki o'zgartirishni batafsil yozing.\n"
        "<i>Masalan: «Bosh sahifadagi «Buyurtma» tugmasi bosilmayapti».</i>"
    )


@router.message(ClientForm.waiting_access_code, F.text)
async def receive_access_code(message: Message, state: FSMContext, session: AsyncSession, user: User) -> None:
    code = message.text.strip().upper()
    res = await session.execute(select(Project).where(Project.access_code == code, Project.is_active.is_(True)))
    project = res.scalars().first()

    if project is None:
        await message.answer("⚠️ Kod noto'g'ri. Qayta urinib ko'ring yoki PM bilan bog'laning:")
        return

    if project.client_id is None:
        project.client_id = user.id
        await session.commit()

    await state.set_state(ClientForm.waiting_message)
    await message.answer(
        f"✅ Loyihaga bog'landingiz: <b>{project.name}</b>\n\n"
        "Endi muammo yoki o'zgartirishni batafsil yozing.\n"
        "<i>Masalan: «Bosh sahifadagi «Buyurtma» tugmasi bosilmayapti».</i>"
    )


@router.message(ClientForm.waiting_message, F.text)
async def receive_request(message: Message, state: FSMContext, session: AsyncSession, user: User) -> None:
    await state.clear()

    # Mijozning faol loyihasini aniqlaymiz
    res = await session.execute(
        select(Project).where(Project.client_id == user.id, Project.is_active.is_(True))
    )
    project = res.scalars().first()
    if project is None:
        await message.answer(
            "⚠️ Sizga hali loyiha (sayt) biriktirilmagan.\n"
            "Iltimos, Proyekt Menejerga murojaat qiling."
        )
        return

    # AI turkumlaydi
    parsed = await classify_task(message.text)
    category = TaskCategory(parsed["category"])

    task = Task(
        project_id=project.id,
        client_id=user.id,
        developer_id=project.developer_id,   # avtomatik loyiha dasturchisiga
        title=parsed["title"],
        description=message.text,
        category=category.value,
        status=TaskStatus.NEW.value,
        sla_hours=parsed["sla_hours"],
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)

    # Mijozga tasdiq
    await message.answer(
        f"✅ Murojaatingiz qabul qilindi!\n\n"
        f"🆔 Vazifa: <code>#{task.id}</code>\n"
        f"📁 Loyiha: <b>{project.name}</b>\n"
        f"🏷 Turkum: {category.label}\n"
        f"📌 Holat: {TaskStatus.NEW.label}\n\n"
        "Holat o'zgarganda sizga xabar beramiz."
    )

    # Dasturchiga yo'naltirish
    dev_text = (
        f"🔔 <b>Yangi vazifa!</b>\n\n"
        f"🆔 <code>#{task.id}</code>\n"
        f"📁 {project.name}\n"
        f"🏷 {category.label}\n"
        f"👤 Mijoz: {user.full_name}\n\n"
        f"📝 {message.text}"
    )
    if task.developer_id:
        await notify_user(
            message.bot, session, task.developer_id, dev_text,
            reply_markup=task_actions_kb(task.id, task.status),
        )

    # PMga nusxa (ogohlantirish)
    await notify_pms(
        message.bot, session,
        f"📎 <b>Yangi murojaat</b> (nusxa)\n🆔 #{task.id} · {project.name}\n🏷 {category.label}",
    )


@router.message(F.text == "📋 Mening vazifalarim")
async def my_tasks(message: Message, session: AsyncSession, user: User) -> None:
    res = await session.execute(
        select(Task).where(Task.client_id == user.id).order_by(Task.created_at.desc()).limit(10)
    )
    tasks = res.scalars().all()
    if not tasks:
        await message.answer("Sizda hali vazifalar yo'q.")
        return

    lines = ["<b>Sizning vazifalaringiz:</b>\n"]
    for t in tasks:
        lines.append(
            f"🆔 <code>#{t.id}</code> — {TaskCategory(t.category).label}\n"
            f"   {t.title}\n   Holat: {TaskStatus(t.status).label}\n"
        )
    await message.answer("\n".join(lines))
