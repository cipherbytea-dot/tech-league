"""Alat `check_compliance`: kepatuhan format terhadap aturan ruleset (§6.4).

Deterministik dan tanpa jaringan. Pengukuran dapat disuntik; bila tidak, alat
memanggil ``measure_format`` internal. Batas dibaca dari aturan ruleset
tersimpan. Pembacaan berkas dipindah ke thread agar event loop tidak tertahan.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.compliance import check_format_compliance, needs_text_blocks
from app.services.document_text import read_text_blocks
from app.services.rulesets import load_rules
from app.tools.envelope import (
    DOCUMENT_NOT_FOUND,
    INTERNAL,
    INVALID_INPUT,
    RULESET_NOT_FOUND,
    ToolError,
    failure,
    success,
)
from app.tools.measure_format import measure_format

TOOL_NAME = "check_compliance"
DocumentResolver = Callable[[str], Path]


def _ruleset_id(value: str | None) -> uuid.UUID:
    if not isinstance(value, str) or not value:
        raise ToolError(INVALID_INPUT, "ruleset_id wajib berupa UUID yang valid.")
    try:
        return uuid.UUID(value)
    except ValueError as error:
        raise ToolError(INVALID_INPUT, "ruleset_id wajib berupa UUID yang valid.") from error


async def check_compliance(
    document_id: str,
    ruleset_id: str,
    session: AsyncSession,
    resolve: DocumentResolver,
    measurements: dict[str, Any] | None = None,
) -> dict:
    """Jalankan pemeriksaan kepatuhan format dengan amplop kontrak §6.0."""
    started = time.perf_counter()
    if not isinstance(document_id, str) or not document_id:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "document_id wajib berupa teks tidak kosong."),
            started,
        )
    try:
        identifier = _ruleset_id(ruleset_id)
        rules = await load_rules(session, identifier)
        if not rules:
            raise ToolError(
                RULESET_NOT_FOUND,
                "Ruleset tidak ditemukan atau tidak memiliki aturan aktif.",
            )
        if measurements is None:
            measurement = await asyncio.to_thread(measure_format, document_id, resolve)
            if not measurement.get("ok"):
                error = measurement.get("error") or {}
                raise ToolError(
                    error.get("code", INTERNAL),
                    error.get("message", "Pengukuran format gagal."),
                )
            measurements = measurement.get("data") or {}
        blocks = None
        if needs_text_blocks(rules):
            _, blocks = await asyncio.to_thread(read_text_blocks, resolve(document_id))
        data: dict[str, Any] = {
            "document_id": document_id,
            "ruleset_id": str(identifier),
        }
        data.update(check_format_compliance(rules, measurements, blocks=blocks))
        return success(TOOL_NAME, data, started)
    except FileNotFoundError:
        await session.rollback()
        return failure(
            TOOL_NAME,
            ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan."),
            started,
        )
    except ToolError as error:
        await session.rollback()
        return failure(TOOL_NAME, error, started)
    except Exception:
        await session.rollback()
        return failure(
            TOOL_NAME,
            ToolError(INTERNAL, "Pemeriksaan kepatuhan gagal karena kesalahan internal."),
            started,
        )


__all__ = ["TOOL_NAME", "check_compliance"]
