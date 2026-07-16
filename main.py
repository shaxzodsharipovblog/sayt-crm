"""Bot kirish nuqtasi (long-polling).

Ishga tushirish:
    python main.py
Meta Ads webhook alohida jarayon:
    python -m webhook.meta_ads   (yoki uvicorn webhook.meta_ads:app)
"""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import settings
from database.db import init_db
from handlers import setup_routers
from middlewares.auth import AuthMiddleware
from services.scheduler import setup_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("bot")


async def main() -> None:
    # 1) Ma'lumotlar bazasini tayyorlash (jadvallar + PM bootstrap)
    await init_db()

    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    # 2) Middleware — har bir yangilanishga user + session biriktiradi
    dp.update.middleware(AuthMiddleware())

    # 3) Routerlar (rol filtrlari bilan)
    dp.include_router(setup_routers())

    # 4) Eslatmalar scheduleri (Ko'tarmadi lidlar)
    scheduler = setup_scheduler(bot)
    scheduler.start()

    # webhook moduli lid kelganda foydalanishi uchun bot obyektini ulashamiz
    from webhook import shared
    shared.bot = bot

    logger.info("Bot ishga tushdi ✅")
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot to'xtatildi.")
