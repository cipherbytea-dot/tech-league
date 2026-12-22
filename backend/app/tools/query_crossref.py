"""Alat `query_crossref`: metadata dan status penarikan Crossref (§6.7).

Pembungkus amplop §6.0 di atas `CrossrefClient`. Jaringan hanya terjadi di dalam
klien; alat ini memvalidasi masukan dan memetakan galat ke kode kontrak.
"""

from __future__ import annotations

import time
from typing import Any

from app.services.crossref import CrossrefClient
from app.services.http import UpstreamError
from app.tools.envelope import INTERNAL, INVALID_INPUT, ToolError, failure, success

TOOL_NAME = "query_crossref"
_QUERY_KEYS = frozenset({"mode", "doi", "title", "authors", "year", "limit", "force_refresh"})


async def query_crossref(
    payload: dict[str, Any],
    *,
    client: CrossrefClient,
) -> dict[str, Any]:
    """Jalankan kueri Crossref; kembalikan amplop §6.0 dengan data §6.7."""
    started = time.perf_counter()
    if not isinstance(payload, dict):
        return failure(TOOL_NAME, ToolError(INVALID_INPUT, "payload wajib objek."), started)
    try:
        kwargs = {key: value for key, value in payload.items() if key in _QUERY_KEYS}
        mode = kwargs.get("mode")
        if not isinstance(mode, str) or not mode.strip():
            raise ToolError(INVALID_INPUT, "mode wajib berupa teks (doi/search).")
        data = await client.query(**kwargs)
        return success(TOOL_NAME, data, started)
    except ToolError as error:
        return failure(TOOL_NAME, error, started)
    except UpstreamError as error:
        return failure(
            TOOL_NAME,
            ToolError(error.code, error.message, retryable=error.retryable),
            started,
        )
    except ValueError as error:
        return failure(TOOL_NAME, ToolError(INVALID_INPUT, str(error)), started)
    except Exception:
        return failure(TOOL_NAME, ToolError(INTERNAL, "Kueri Crossref gagal."), started)


__all__ = ["TOOL_NAME", "query_crossref"]
