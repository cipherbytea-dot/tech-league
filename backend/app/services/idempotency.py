"""Kunci idempotensi endpoint permanen sesuai kontrak §1.6.

Kunci disimpan bersama hash isi permintaan. Kunci sama dengan isi berbeda
ditolak ``409 IDEMPOTENCY_CONFLICT``; kunci sama dengan isi sama memutar ulang
respons pertama tanpa efek ganda. Masa simpan minimal 24 jam.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import ApiError
from app.db.models import IdempotencyKey

IDEMPOTENCY_WINDOW = timedelta(hours=24)
MAX_KEY_LENGTH = 128
MIN_KEY_LENGTH = 8


def normalize_key(raw: str | None) -> str:
    """Validasi header ``Idempotency-Key`` (8–128 karakter)."""
    key = (raw or "").strip()
    if len(key) < MIN_KEY_LENGTH or len(key) > MAX_KEY_LENGTH:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Header Idempotency-Key wajib 8 sampai 128 karakter.",
            details={"header": "Idempotency-Key"},
        )
    return key


def request_fingerprint(scope: str, body: Any) -> str:
    """Hash kanonik dari cakupan endpoint dan isi permintaan."""
    encoded = json.dumps(
        {"scope": scope, "body": body},
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _expired(created_at: datetime) -> bool:
    moment = created_at if created_at.tzinfo else created_at.replace(tzinfo=UTC)
    return datetime.now(UTC) - moment > IDEMPOTENCY_WINDOW


async def recall(
    session: AsyncSession,
    key: str,
    scope: str,
    fingerprint: str,
) -> dict[str, Any] | None:
    """Kembalikan respons tersimpan, atau ``None`` bila kunci belum dipakai."""
    row = await session.get(IdempotencyKey, key)
    if row is not None and _expired(row.created_at):
        # Kunci kedaluwarsa boleh dipakai lagi: hapus baris lama agar kunci baru
        # dengan nilai sama tidak bentrok pada primary key.
        await session.delete(row)
        await session.flush()
        return None
    if row is None:
        return None
    if row.scope != scope or row.request_hash != fingerprint:
        raise ApiError(
            409,
            "IDEMPOTENCY_CONFLICT",
            "Idempotency-Key dipakai untuk isi permintaan yang berbeda.",
        )
    return {"status": row.response_status, "body": row.response_body}


def remember(
    session: AsyncSession,
    key: str,
    scope: str,
    fingerprint: str,
    status: int,
    body: dict[str, Any],
) -> None:
    """Tambahkan baris kunci pada transaksi pemanggil; commit oleh pemanggil."""
    session.add(
        IdempotencyKey(
            key=key,
            scope=scope,
            request_hash=fingerprint,
            response_status=status,
            response_body=body,
        )
    )
