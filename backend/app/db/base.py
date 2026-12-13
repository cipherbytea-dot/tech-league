"""Metadata tabel bersama untuk model dan Alembic."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Kelas dasar semua model SQLAlchemy."""


def utcnow() -> datetime:
    """Waktu sekarang dalam UTC dengan zona waktu eksplisit."""
    return datetime.now(UTC)
