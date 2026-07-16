"""Async engine, session factory va jadvallarni yaratish.

SQLite MUHIM ESLATMA:
  SQLAlchemy ORM 'PRIMARY KEY (id)' (table-constraint) shakli yozadi.
  Bu SQLite da id ustunini rowid alias qilmaydi — INSERT da id=NULL xatoligi chiqadi.
  Shu sababli SQLite uchun raw SQL ishlatiladi: 'id INTEGER PRIMARY KEY' (inline).
  PostgreSQL uchun standart metadata.create_all() ishlatiladi.
"""
from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import settings
from database.enums import Role
from database.models import Base, User

_is_sqlite = settings.database_url.startswith("sqlite")

engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)
if _is_sqlite:
    # RETURNING o'chiriladi — SQLite cursor.lastrowid ishlatadi
    engine.sync_engine.dialect.implicit_returning = False
    engine.sync_engine.dialect.insert_returning = False
    engine.sync_engine.dialect.update_returning = False

async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# SQLite uchun inline PRIMARY KEY bilan to'g'ri DDL
_SQLITE_DDL = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY,
    telegram_id INTEGER NOT NULL UNIQUE,
    full_name   TEXT    NOT NULL,
    username    TEXT,
    phone       TEXT,
    role        TEXT    NOT NULL DEFAULT 'client',
    is_active   INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS projects (
    id           INTEGER PRIMARY KEY,
    name         TEXT    NOT NULL,
    access_code  TEXT    NOT NULL UNIQUE,
    url          TEXT,
    client_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
    developer_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    is_active    INTEGER NOT NULL DEFAULT 1,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS tasks (
    id           INTEGER PRIMARY KEY,
    project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    client_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
    developer_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    title        TEXT    NOT NULL,
    description  TEXT,
    category     TEXT    NOT NULL DEFAULT 'bug',
    status       TEXT    NOT NULL DEFAULT 'new',
    sla_hours    INTEGER NOT NULL DEFAULT 24,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    started_at   TEXT,
    closed_at    TEXT
);
CREATE TABLE IF NOT EXISTS leads (
    id          INTEGER PRIMARY KEY,
    full_name   TEXT    NOT NULL,
    phone       TEXT,
    campaign    TEXT,
    source      TEXT    NOT NULL DEFAULT 'meta_ads',
    operator_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    status      TEXT    NOT NULL DEFAULT 'new',
    comment     TEXT,
    reminder_at TEXT,
    reminded    INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_tasks_developer ON tasks(developer_id);
CREATE INDEX IF NOT EXISTS idx_tasks_status    ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_leads_operator  ON leads(operator_id);
CREATE INDEX IF NOT EXISTS idx_leads_status    ON leads(status);
"""


async def init_db() -> None:
    """Jadvallarni yaratadi va .env dagi PM ID larni bootstrap qiladi."""
    async with engine.begin() as conn:
        if _is_sqlite:
            # SQLite: raw SQL bilan inline PRIMARY KEY
            for stmt in _SQLITE_DDL.split(";"):
                stmt = stmt.strip()
                if stmt:
                    await conn.execute(text(stmt))
        else:
            # PostgreSQL: ORM metadata
            await conn.run_sync(Base.metadata.create_all)

    # PM larni avtomatik ro'yxatga olish
    if settings.pm_ids:
        from sqlalchemy import select
        async with async_session_maker() as session:
            for tg_id in settings.pm_ids:
                res = await session.execute(select(User).where(User.telegram_id == tg_id))
                user = res.scalar_one_or_none()
                if user is None:
                    session.add(User(telegram_id=tg_id, full_name="PM", role=Role.PM.value))
                elif user.role != Role.PM.value:
                    user.role = Role.PM.value
            await session.commit()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session
