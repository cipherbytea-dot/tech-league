"""Uji migrasi Alembic pada basis data SQLite baru."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config


def test_migrasi_penuh_dari_database_kosong(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Seluruh migrasi berjalan dari kosong sampai head terbaru."""
    backend = Path(__file__).resolve().parents[1]
    database = tmp_path / "migrasi.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{database}")
    config = Config(str(backend / "alembic.ini"))
    config.set_main_option("script_location", str(backend / "migrations"))

    command.upgrade(config, "head")

    connection = sqlite3.connect(database)
    try:
        project_info = list(connection.execute("pragma table_info(projects)"))
        project_columns = {row[1] for row in project_info}
        project_not_null = {row[1]: bool(row[3]) for row in project_info}
        run_columns = {row[1] for row in connection.execute("pragma table_info(runs)")}
        tables = {
            row[0]
            for row in connection.execute("select name from sqlite_master where type='table'")
        }
    finally:
        connection.close()
    assert "citation_style" in project_columns
    assert project_not_null["deadline_at"] is False
    assert "base_document_id" in run_columns
    assert {
        "revisions",
        "artifacts",
        "monitoring_jobs",
        "monitoring_alerts",
        "password_reset_tokens",
        "chat_messages",
    } <= tables
    assert "share_links" not in tables
