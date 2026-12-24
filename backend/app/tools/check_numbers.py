"""Alat `check_numbers`: konsistensi anggaran, durasi, anggota, dan judul.

Deterministik dan tanpa jaringan. Batas dibaca dari aturan ruleset tersimpan
sesuai ``docs/KONTRAK_API.md`` §6.6. Pembacaan berkas dipindah ke thread agar
event loop API tidak tertahan.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import Callable
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.document_text import read_text_blocks
from app.services.numbers import check_number_blocks, limits_from_rules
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

TOOL_NAME = "check_numbers"
DocumentResolver = Callable[[str], Path]


def _ruleset_id(value: str | None) -> uuid.UUID:
    if not isinstance(value, str) or not value:
        raise ToolError(INVALID_INPUT, "ruleset_id wajib berupa UUID yang valid.")
    try:
        return uuid.UUID(value)
    except ValueError as error:
        raise ToolError(INVALID_INPUT, "ruleset_id wajib berupa UUID yang valid.") from error


async def check_numbers(
    document_id: str,
    ruleset_id: str,
    session: AsyncSession,
    resolve: DocumentResolver,
    *,
    proposal_type: str | None = None,
) -> dict:
    """Jalankan pemeriksaan angka dengan amplop kontrak §6.0."""
    started = time.perf_counter()
    if not isinstance(document_id, str) or not document_id:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "document_id wajib berupa teks tidak kosong."),
            started,
        )
    if proposal_type is not None and not isinstance(proposal_type, str):
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "proposal_type wajib berupa teks atau null."),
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
        document_format, blocks = await asyncio.to_thread(read_text_blocks, resolve(document_id))
        data = {
            "document_id": document_id,
            "format": document_format,
            "ruleset_id": str(identifier),
        }
        limits = limits_from_rules(rules, proposal_type)
        data.update(check_number_blocks(blocks, limits))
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
            ToolError(INTERNAL, "Pemeriksaan angka gagal karena kesalahan internal."),
            started,
        )
