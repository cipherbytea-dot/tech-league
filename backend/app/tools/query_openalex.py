"""Alat `query_openalex`: sumber metadata kedua termasuk status penarikan (§6.8).

Pembungkus amplop §6.0 di atas `OpenAlexClient`. Jaringan hanya terjadi di dalam
klien; alat ini memvalidasi masukan dan memetakan galat ke kode kontrak.
"""

from __future__ import annotations

import time
from typing import Any

from app.services.http import UpstreamError
from app.services.openalex import OpenAlexClient
from app.tools.envelope import INTERNAL, INVALID_INPUT, ToolError, failure, success

TOOL_NAME = "query_openalex"
_QUERY_KEYS = frozenset({"doi", "title", "year", "limit"})


async def query_openalex(
    payload: dict[str, Any],
    *,
    client: OpenAlexClient,
) -> dict[str, Any]:
    """Jalankan kueri OpenAlex; kembalikan amplop §6.0 dengan data §6.8."""
    started = time.perf_counter()
    if not isinstance(payload, dict):
        return failure(TOOL_NAME, ToolError(INVALID_INPUT, "payload wajib objek."), started)
    try:
        kwargs = {key: value for key, value in payload.items() if key in _QUERY_KEYS}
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
        return failure(TOOL_NAME, ToolError(INTERNAL, "Kueri OpenAlex gagal."), started)


__all__ = ["TOOL_NAME", "query_openalex"]
