"""Alat `crosscheck_citations`: lintas-cek kutipan dan daftar pustaka.

Deterministik dan tanpa jaringan. Bentuk masukan/keluaran mengikuti
``docs/KONTRAK_API.md`` §6.5. Penyimpanan dokumen disuntik agar alat dapat diuji
tanpa basis data.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from app.services.citations import crosscheck_blocks
from app.services.document_text import read_text_blocks
from app.tools.envelope import (
    DOCUMENT_NOT_FOUND,
    INTERNAL,
    INVALID_INPUT,
    ToolError,
    failure,
    success,
)

TOOL_NAME = "crosscheck_citations"
STYLES = {"apa", "ieee", "auto"}
DocumentResolver = Callable[[str], Path]


def crosscheck_citations(
    document_id: str,
    style: str,
    resolve: DocumentResolver,
) -> dict:
    """Jalankan lintas-cek sitasi dengan amplop kontrak §6.0."""
    started = time.perf_counter()
    if not isinstance(document_id, str) or not document_id:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "document_id wajib berupa teks tidak kosong."),
            started,
        )
    if style not in STYLES:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "style wajib salah satu dari apa, ieee, atau auto."),
            started,
        )
    try:
        document_format, blocks = read_text_blocks(resolve(document_id))
        data = {"document_id": document_id, "format": document_format}
        data.update(crosscheck_blocks(blocks, style))
        return success(TOOL_NAME, data, started)
    except FileNotFoundError:
        return failure(
            TOOL_NAME,
            ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan."),
            started,
        )
    except ToolError as error:
        return failure(TOOL_NAME, error, started)
    except Exception:
        return failure(
            TOOL_NAME,
            ToolError(INTERNAL, "Pemeriksaan sitasi gagal karena kesalahan internal."),
            started,
        )
