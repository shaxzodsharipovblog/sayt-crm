"""Dasturchi (Developer) handlerlari.

Ruxsat: o'ziga biriktirilgan loyihalar va vazifalarni ko'radi;
holatni [Jarayonda]/[Tugatildi] ga o'zgartiradi.
Hisobot ko'rish huquqi YO'Q (hisobot handlerlari RoleFilter(PM) bilan yopilgan).
"""
from __future__ import annotations

from datetime import datetime

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums import Role, TaskCategory, TaskStatus
from database.models import Project, Task, User
from keyboards.callbacks import TaskCB
from keyboards.inline import task_actions_kb
from middlewares.role_filter import RoleFilter
from services.notify import notify_pms, notify_user

router = Router(name="developer")
router.message.filter(RoleFilter(Role.DEVELOPER))
router.callback_query.filter(RoleFilter(Role.DEVELOPER))


@router.message(F.text == "📁 Loyihalarim")
async def my_projects(message: Message, session: AsyncSession, user: User) -> None:
    res = await session.execute(
        select(Project).where(Project.developer_id == user.id, Project.is_active.is_(True))
    )
    projects = res.scalars().all()
    if not projects:
        await message.answer("Sizga biriktirilgan loyihalar yo'q.")
        return
    lines = ["<b>Mas'ul loyihalaringiz:</b>\n"]
    lines += [f"📁 <b>{p.name}</b>" for p in projects]
    await message.answer("\n".join(lines))


@router.message(F.text == "📋 Vazifalarim")
async def my_tasks(message: Message, session: AsyncSession, user: User) -> None:
    res = await session.execute(
        select(Task)
        .where(Task.developer_id == user.id, Task.status != TaskStatus.DONE.value)
        .order_by(Task.created_at.desc())
    )
    tasks = res.scalars().all()
    if not tasks:
        await message.answer("Ochiq vazifalaringiz yo'q. ✅")
        return
    for t in tasks:
        await message.answer(
            f"🆔 <code>#{t.id}</code> — {TaskCategory(t.category).label}\n"
            f"<b>{t.title}</b>\n\n{t.description or ''}\n\n"
            f"Holat: {TaskStatus(t.status).label}",
            reply_markup=task_actions_kb(t.id, t.status),
        )


@router.callback_query(TaskCB.filter(F.action == "start"))
async def task_start(cb: CallbackQuery, callback_data: TaskCB, session: AsyncSession, user: User) -> None:
    task = await session.get(Task, callback_data.task_id)
    if not task or task.developer_id != user.id:
        await cb.answer("Bu vazifa sizga tegishli emas.", show_alert=True)
        return
    task.status = TaskStatus.IN_PROGRESS.value
    task.started_at = datetime.utcnow()
    await session.commit()

    await cb.message.edit_reply_markup(reply_markup=task_actions_kb(task.id, task.status))
    await cb.answer("Vazifa jarayonga olindi.")
    await _notify_progress(cb, session, task, TaskStatus.IN_PROGRESS)


@router.callback_query(TaskCB.filter(F.action == "done"))
async def task_done(cb: CallbackQuery, callback_data: TaskCB, session: AsyncSession, user: User) -> None:
    task = await session.get(Task, callback_data.task_id)
    if not task or task.developer_id != user.id:
        await cb.answer("Bu vazifa sizga tegishli emas.", show_alert=True)
        return
    task.status = TaskStatus.DONE.value
    task.closed_at = datetime.utcnow()
    await session.commit()

    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.answer("Vazifa tugatildi! ✅")
    await _notify_progress(cb, session, task, TaskStatus.DONE)


async def _notify_progress(cb: CallbackQuery, session: AsyncSession, task: Task, status: TaskStatus) -> None:
    """Mijoz va PMga holat o'zgarishi haqida xabar."""
    dev: User = await session.get(User, task.developer_id)
    if task.client_id:
        await notify_user(
            cb.bot, session, task.client_id,
            f"🔔 Vazifangiz holati yangilandi\n🆔 #{task.id}\nHolat: {status.label}",
        )
    await notify_pms(
        cb.bot, session,
        f"📈 Holat: <code>#{task.id}</code> → {status.label}\n👨‍💻 {dev.full_name if dev else '-'}",
    )
