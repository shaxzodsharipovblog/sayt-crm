"""Anthropic (Claude) AI yadrosi bilan aloqa qatlami."""
from __future__ import annotations

import json

from anthropic import AsyncAnthropic

from ai.prompt import CLASSIFY_PROMPT, SYSTEM_PROMPT
from config import settings
from database.enums import TaskCategory

client = AsyncAnthropic(api_key=settings.anthropic_api_key)


async def ask_ai(user_prompt: str, *, role_context: str = "") -> str:
    """Umumiy so'rov — masalan PM uchun hisobot matnini shakllantirish.

    role_context: joriy foydalanuvchi roli va unga ruxsat etilgan doiradagi DB ma'lumotlari.
    """
    system = SYSTEM_PROMPT
    if role_context:
        system += f"\n\n### JORIY KONTEKST (DB dan olingan, faqat shunga tayaning):\n{role_context}"

    resp = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=2000,
        system=system,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return "".join(block.text for block in resp.content if block.type == "text")


async def classify_task(message_text: str) -> dict:
    """Mijoz murojaatini turkumga ajratadi (bug/design/text/feature)."""
    prompt = CLASSIFY_PROMPT.replace("{message}", message_text)
    resp = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = "".join(block.text for block in resp.content if block.type == "text").strip()
    try:
        # AI ba'zan ```json ... ``` bilan o'raydi — tozalaymiz
        raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(raw)
        category = data.get("category", "bug")
        if category not in {c.value for c in TaskCategory}:
            category = "bug"
        return {
            "category": category,
            "title": data.get("title", message_text[:60]),
            "sla_hours": int(data.get("sla_hours", 24)),
        }
    except (json.JSONDecodeError, ValueError):
        # AI ishlamasa — xavfsiz zaxira qiymat
        return {"category": "bug", "title": message_text[:60], "sla_hours": 24}
