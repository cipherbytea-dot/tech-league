"""Alat `read_document`: ambil teks dan struktur dari DOCX/PDF.

Kontrak ``docs/KONTRAK_API.md`` §6.1. Pembacaan berkas dipindah ke thread dan
penyimpanan ``documents.parsed_json``/``page_count`` dilakukan bila sesi basis
data disuntikkan.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document
from app.services.document_structure import read_document_file
from app.tools.envelope import (
    DOCUMENT_NOT_FOUND,
    INTERNAL,
    INVALID_INPUT,
    ToolError,
    failure,
    success,
)

TOOL_NAME = "read_document"
DocumentResolver = Callable[[str], Path]


async def _persist(
    session: AsyncSession,
    document_id: str,
    data: dict[str, Any],
) -> None:
    """Simpan hasil baca internal ke dokumen agar tidak perlu dibaca ulang."""
    try:
        identifier = uuid.UUID(document_id)
    except ValueError as error:
        raise ToolError(INVALID_INPUT, "document_id wajib berupa UUID yang valid.") from error
    document = await session.get(Document, identifier)
    if document is None:
        raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan.")
    document.parsed_json = data
    document.page_count = data.get("page_count")
    await session.commit()


async def read_document(
    document_id: str,
    resolve: DocumentResolver,
    *,
    session: AsyncSession | None = None,
) -> dict[str, Any]:
    """Baca struktur dokumen dengan amplop kontrak §6.0."""
    started = time.perf_counter()
    if not isinstance(document_id, str) or not document_id:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "document_id wajib berupa teks tidak kosong."),
            started,
        )
    try:
        path = resolve(document_id)
        structure = await asyncio.to_thread(read_document_file, path)
        data = {"document_id": document_id, **structure}
        if session is not None:
            await _persist(session, document_id, data)
        return success(TOOL_NAME, data, started)
    except FileNotFoundError:
        return failure(
            TOOL_NAME,
            ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan."),
            started,
        )
    except ToolError as error:
        if session is not None:
            await session.rollback()
        return failure(TOOL_NAME, error, started)
    except Exception:
        if session is not None:
            await session.rollback()
        return failure(
            TOOL_NAME,
            ToolError(INTERNAL, "Pembacaan dokumen gagal karena kesalahan internal."),
            started,
        )
