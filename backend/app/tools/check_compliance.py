"""Alat `check_compliance`: uji setiap aturan terhadap pengukuran dan struktur draf.

Kontrak ``docs/KONTRAK_API.md`` §6.4. Deterministik dan tanpa jaringan. Bila
``measurements`` bernilai ``null``, alat memanggil pengukuran internal
``measure_document``. Bentuk temuan mengikuti ``FindingDraft`` §6.0.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.compliance import evaluate_compliance
from app.services.document_structure import read_document_file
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
from app.tools.measure_format import measure_document

TOOL_NAME = "check_compliance"
DocumentResolver = Callable[[str], Path]
MIN_REFERENCES_CODE = "MIN_REFERENCES"


def _identifier(value: str, name: str) -> uuid.UUID:
    if not isinstance(value, str) or not value:
        raise ToolError(INVALID_INPUT, f"{name} wajib berupa UUID yang valid.")
    try:
        return uuid.UUID(value)
    except ValueError as error:
        raise ToolError(INVALID_INPUT, f"{name} wajib berupa UUID yang valid.") from error


def _valid_measurements(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ToolError(INVALID_INPUT, "measurements wajib berupa objek atau null.")
    return value


def _style_from_rules(rules: list[Any]) -> str:
    """Gaya sitasi dari aturan CITATION_STYLE bila ada; bawaan auto."""
    for rule in rules:
        if rule.code != "CITATION_STYLE":
            continue
        params = rule.params if isinstance(rule.params, dict) else {}
        style = str(params.get("style", params.get("value", "auto"))).lower()
        if style in {"apa", "ieee", "auto"}:
            return style
    return "auto"


async def _load_blocks(
    path: Path,
    rules: list[Any],
) -> tuple[str, list[Any] | None]:
    """Baca blok teks hanya bila ada aturan yang membutuhkannya."""
    if not any(rule.code == MIN_REFERENCES_CODE for rule in rules):
        return "", None
    document_format, blocks = await asyncio.to_thread(read_text_blocks, path)
    return document_format, list(blocks)


async def check_compliance(
    document_id: str,
    ruleset_id: str,
    session: AsyncSession,
    resolve: DocumentResolver,
    *,
    measurements: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Jalankan pemeriksaan kepatuhan dengan amplop kontrak §6.0."""
    started = time.perf_counter()
    if not isinstance(document_id, str) or not document_id:
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "document_id wajib berupa teks tidak kosong."),
            started,
        )
    try:
        identifier = _identifier(ruleset_id, "ruleset_id")
        rules = await load_rules(session, identifier)
        if not rules:
            raise ToolError(
                RULESET_NOT_FOUND,
                "Ruleset tidak ditemukan atau tidak memiliki aturan aktif.",
            )
        path = resolve(document_id)
        if not path.is_file():
            raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen tidak ditemukan.")
        if measurements is None:
            measurement = await asyncio.to_thread(measure_document, path)
        else:
            measurement = _valid_measurements(measurements)
        document_format = str(measurement.get("format") or "")
        structure = await asyncio.to_thread(read_document_file, path)
        _blocks_format, blocks = await _load_blocks(path, rules)
        outcome = evaluate_compliance(
            rules,
            measurement=measurement,
            structure=structure,
            document_format=document_format,
            blocks=blocks,
            style=_style_from_rules(rules),
        )
        data = {
            "document_id": document_id,
            "ruleset_id": str(identifier),
            "format": document_format,
            **outcome,
        }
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
            ToolError(INTERNAL, "Pemeriksaan kepatuhan gagal karena kesalahan internal."),
            started,
        )
