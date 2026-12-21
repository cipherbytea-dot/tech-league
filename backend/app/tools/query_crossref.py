"""Alat `query_crossref`: verifikasi metadata dan status penarikan.

Kontrak ``docs/KONTRAK_API.md`` §6.7. Klien disuntik sebagai argumen agar alat
dapat diuji dengan rekaman respons tanpa jaringan.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from typing import Any

from app.services.http import UpstreamError
from app.tools.envelope import INTERNAL, INVALID_INPUT, ToolError, failure, success

TOOL_NAME = "query_crossref"
MODES = {"doi", "search"}
MIN_LIMIT = 1
MAX_LIMIT = 100


def _optional_text(value: Any, name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ToolError(INVALID_INPUT, f"{name} wajib berupa teks atau null.")
    cleaned = value.strip()
    return cleaned or None


def _optional_year(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolError(INVALID_INPUT, "year wajib berupa bilangan bulat atau null.")
    if not 1800 <= value <= 2100:
        raise ToolError(INVALID_INPUT, "year harus di antara 1800 dan 2100.")
    return value


def _limit(value: Any) -> int:
    if value is None:
        return 5
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolError(INVALID_INPUT, "limit wajib berupa bilangan bulat.")
    if not MIN_LIMIT <= value <= MAX_LIMIT:
        raise ToolError(INVALID_INPUT, f"limit harus di antara {MIN_LIMIT} dan {MAX_LIMIT}.")
    return value


def _boolean(value: Any, name: str) -> bool:
    if value is None:
        return False
    if not isinstance(value, bool):
        raise ToolError(INVALID_INPUT, f"{name} wajib berupa boolean.")
    return value


def _upstream_error(error: UpstreamError) -> ToolError:
    return ToolError(error.code, error.message, retryable=error.retryable)


async def query_crossref(
    client: Any,
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Jalankan kueri Crossref dan bungkus hasilnya dengan amplop kontrak."""
    started = time.perf_counter()
    if not isinstance(payload, Mapping):
        return failure(
            TOOL_NAME,
            ToolError(INVALID_INPUT, "payload wajib berupa objek."),
            started,
        )
    try:
        mode = payload.get("mode")
        if mode not in MODES:
            raise ToolError(INVALID_INPUT, "mode wajib doi atau search.")
        doi = _optional_text(payload.get("doi"), "doi")
        title = _optional_text(payload.get("title"), "title")
        authors = _optional_text(payload.get("authors"), "authors")
        year = _optional_year(payload.get("year"))
        limit = _limit(payload.get("limit"))
        force_refresh = _boolean(payload.get("force_refresh"), "force_refresh")
        if mode == "doi" and not doi:
            raise ToolError(INVALID_INPUT, "mode doi wajib menyertakan doi.")
        if mode == "search" and not title:
            raise ToolError(INVALID_INPUT, "mode search wajib menyertakan title.")
        result = await client.query(
            mode=mode,
            doi=doi,
            title=title,
            authors=authors,
            year=year,
            limit=limit,
            force_refresh=force_refresh,
        )
        cached = bool((result.get("meta") or {}).get("cached", False))
        return success(TOOL_NAME, dict(result), started, cached=cached)
    except UpstreamError as error:
        return failure(TOOL_NAME, _upstream_error(error), started)
    except ValueError as error:
        return failure(TOOL_NAME, ToolError(INVALID_INPUT, str(error)), started)
    except ToolError as error:
        return failure(TOOL_NAME, error, started)
    except Exception:
        return failure(
            TOOL_NAME,
            ToolError(INTERNAL, "Kueri Crossref gagal karena kesalahan internal."),
            started,
        )
