"""Uji resolusi path SQLite dan penyiapan direktori basis data."""

from __future__ import annotations

from pathlib import Path

from app.config import (
    BACKEND_DIR,
    ensure_database_directory,
    load_settings,
    resolve_database_url,
)


def test_resolve_database_url_relatif_dipaku_ke_folder_backend() -> None:
    url = resolve_database_url("sqlite+aiosqlite:///./.local/telisik.db")
    expected = (BACKEND_DIR / ".local" / "telisik.db").resolve().as_posix()
    assert url == f"sqlite+aiosqlite:///{expected}"


def test_resolve_database_url_absolut_tidak_diubah(tmp_path: Path) -> None:
    raw = f"sqlite+aiosqlite:///{(tmp_path / 'data.db').as_posix()}"
    assert resolve_database_url(raw) == raw


def test_resolve_database_url_memori_dan_postgres_tidak_diubah() -> None:
    memory = "sqlite+aiosqlite:///:memory:"
    postgres = "postgresql+asyncpg://user:pass@host/db"
    assert resolve_database_url(memory) == memory
    assert resolve_database_url(postgres) == postgres


def test_load_settings_default_sqlite_mutlak() -> None:
    settings = load_settings({"APP_ENV": "development"})
    expected = f"sqlite+aiosqlite:///{(BACKEND_DIR / '.local' / 'telisik.db').resolve().as_posix()}"
    assert settings.database_url == expected


def test_ensure_database_directory_membuat_induk(tmp_path: Path) -> None:
    database = tmp_path / "nested" / "telisik.db"
    ensure_database_directory(f"sqlite+aiosqlite:///{database.as_posix()}")
    assert database.parent.is_dir()
