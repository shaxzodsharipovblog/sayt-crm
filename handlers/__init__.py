"""Barcha routerlarni yig'ish. Ulanish tartibi muhim:

PM, Dasturchi, Operator, Mijoz routerlari o'z rollari bo'yicha filtrlangan.
common eng oxirida — u ushlanmagan xabarlar uchun (jumladan ruxsatsiz hisobot so'rovi).
"""
from aiogram import Router

from handlers import client, common, developer, operator, pm


def setup_routers() -> Router:
    root = Router(name="root")
    root.include_router(pm.router)
    root.include_router(developer.router)
    root.include_router(operator.router)
    root.include_router(client.router)
    root.include_router(common.router)  # fallback / guard oxirida
    return root
