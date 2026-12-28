"""Pembuatan engine dan sesi basis data.

SQLite dipakai untuk pengembangan dan uji; PostgreSQL (Supabase) dipakai di
produksi lewat ``DATABASE_URL`` yang sama bentuknya.
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def build_engine(database_url: str, *, echo: bool = False) -> AsyncEngine:
    """Buat engine async; SQLite mendapat ``StaticPool`` agar satu berkas stabil."""
    connect_args: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_async_engine(
        database_url,
        echo=echo,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def build_session_factory(
    engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    """Buat pabrik sesi dengan ``expire_on_commit=False`` untuk respons API."""
    return async_sessionmaker(engine, expire_on_commit=False)


def enable_sqlite_foreign_keys(engine: AsyncEngine) -> None:
    """Aktifkan penegakan foreign key yang default mati pada SQLite."""
    if engine.dialect.name != "sqlite":
        return

    @sa.event.listens_for(engine.sync_engine, "connect")
    def _set_pragma(dbapi_connection: object, _record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        if ":memory:" not in str(engine.url):
            cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()
