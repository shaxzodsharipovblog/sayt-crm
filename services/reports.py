"""Hisobot uchun DB dan xom statistikani yig'ish (faqat PM chaqiradi).

Bu yerda faqat aniq raqamlar hisoblanadi; matnli tahlilni AI (ai/core.py) yozadi.
Shu tarzda AI hech narsa to'qib chiqarmaydi — faqat berilgan loglarga tayanadi.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums import LeadStatus, TaskStatus
from database.models import Lead, Task, User


async def developer_report(
    session: AsyncSession, start: datetime, end: datetime, emp_id: int = 0
) -> str:
    """Dasturchi(lar) unumdorligi: vazifalar, o'rtacha bajarish vaqti, SLA kechikishlar."""
    cond = [Task.created_at >= start, Task.created_at < end]
    if emp_id:
        cond.append(Task.developer_id == emp_id)

    total = await session.scalar(select(func.count(Task.id)).where(and_(*cond))) or 0
    done = await session.scalar(
        select(func.count(Task.id)).where(and_(*cond, Task.status == TaskStatus.DONE.value))
    ) or 0
    in_progress = await session.scalar(
        select(func.count(Task.id)).where(and_(*cond, Task.status == TaskStatus.IN_PROGRESS.value))
    ) or 0

    # O'rtacha bajarish vaqti (soatlarda) va SLA kechikishlar
    rows = (await session.execute(
        select(Task.created_at, Task.closed_at, Task.sla_hours).where(
            and_(*cond, Task.status == TaskStatus.DONE.value, Task.closed_at.is_not(None))
        )
    )).all()

    durations = []
    sla_breaches = 0
    for created, closed, sla in rows:
        hrs = (closed - created).total_seconds() / 3600
        durations.append(hrs)
        if hrs > (sla or 24):
            sla_breaches += 1
    avg_hours = round(sum(durations) / len(durations), 1) if durations else 0

    lines = [
        "XODIM TAHLILI (Dasturchi):",
        f"- Jami vazifalar: {total}",
        f"- Tugatildi: {done}",
        f"- Jarayonda: {in_progress}",
        f"- Yangi/ochiq: {total - done - in_progress}",
        f"- O'rtacha bajarish vaqti: {avg_hours} soat",
        f"- SLA (muddat) dan kechikishlar: {sla_breaches} ta",
    ]
    return "\n".join(lines)


async def operator_report(
    session: AsyncSession, start: datetime, end: datetime, emp_id: int = 0
) -> str:
    """Operator konversiyasi: lidlar, statuslar bo'yicha taqsimot."""
    cond = [Lead.created_at >= start, Lead.created_at < end]
    if emp_id:
        cond.append(Lead.operator_id == emp_id)

    total = await session.scalar(select(func.count(Lead.id)).where(and_(*cond))) or 0

    by_status = {}
    for st in LeadStatus:
        c = await session.scalar(
            select(func.count(Lead.id)).where(and_(*cond, Lead.status == st.value))
        ) or 0
        by_status[st] = c

    interested = by_status[LeadStatus.INTERESTED]
    conversion = round(interested / total * 100, 1) if total else 0

    lines = [
        "XODIM TAHLILI (Operator):",
        f"- Jami lidlar: {total}",
    ]
    lines += [f"- {st.label}: {cnt}" for st, cnt in by_status.items()]
    lines.append(f"- Konversiya (Qiziqdi %): {conversion}%")
    return "\n".join(lines)


async def general_report(session: AsyncSession, start: datetime, end: datetime) -> str:
    """Umumiy tizim hisoboti: loyihalar, vazifalar va lidlar birga."""
    dev = await developer_report(session, start, end)
    op = await operator_report(session, start, end)
    return f"UMUMIY TIZIM HISOBOTI:\n\n{dev}\n\n{op}"


async def list_employees(session: AsyncSession, role: str) -> list[tuple[int, str]]:
    """Berilgan roldagi faol xodimlar ro'yxati (tugmalar uchun)."""
    res = await session.execute(
        select(User.id, User.full_name).where(User.role == role, User.is_active.is_(True))
    )
    return [(r[0], r[1]) for r in res.all()]
