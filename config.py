"""Loyiha konfiguratsiyasi (.env dan o'qiladi)."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Telegram
    bot_token: str

    # DB
    database_url: str = "sqlite+aiosqlite:///./sayt_xizmati.db"

    # Anthropic
    anthropic_api_key: str
    anthropic_model: str = "claude-opus-4-8"

    # Webhook
    meta_verify_token: str = "verify_token"
    webhook_host: str = "0.0.0.0"
    webhook_port: int = 8000

    # PM foydalanuvchilar (birinchi ishga tushirishda avtomatik PM qilinadi)
    pm_telegram_ids: str = ""

    @property
    def pm_ids(self) -> list[int]:
        return [int(x) for x in self.pm_telegram_ids.split(",") if x.strip()]


settings = Settings()
