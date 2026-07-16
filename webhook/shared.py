"""main.py va webhook o'rtasida bot obyektini ulashish uchun."""
from __future__ import annotations

from aiogram import Bot

# main.py ishga tushganda to'ldiriladi. Webhook alohida jarayonda ishlasa,
# meta_ads.py o'zi Bot yaratadi (pastdagi get_bot ga qarang).
bot: Bot | None = None
