"""Hisobot davrlarini (bugun/kecha/hafta/oy/oraliq) sanaga aylantirish."""
from __future__ import annotations

from datetime import datetime, time, timedelta


def resolve_period(period: str) -> tuple[datetime, datetime, str]:
    """(boshlanish, tugash, o'zbekcha_nom) qaytaradi."""
    now = datetime.utcnow()
    today = datetime.combine(now.date(), time.min)

    if period == "today":
        return today, now, "Bugun"
    if period == "yesterday":
        y = today - timedelta(days=1)
        return y, today, "Kecha"
    if period == "week":
        return today - timedelta(days=7), now, "Oxirgi 7 kun"
    if period == "month":
        return today - timedelta(days=30), now, "Oxirgi 30 kun"
    # fallback
    return today, now, "Bugun"


def parse_custom_range(text: str) -> tuple[datetime, datetime, str] | None:
    """'2026-07-01 2026-07-10' formatidagi oraliqni o'qiydi."""
    parts = text.replace(",", " ").split()
    if len(parts) != 2:
        return None
    try:
        start = datetime.strptime(parts[0], "%Y-%m-%d")
        end = datetime.strptime(parts[1], "%Y-%m-%d") + timedelta(days=1)
        return start, end, f"{parts[0]} — {parts[1]}"
    except ValueError:
        return None
