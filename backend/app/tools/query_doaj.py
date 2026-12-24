"""Alat `query_doaj`: sumber metadata ketiga, jurnal akses terbuka (§6.9).

Pembungkus amplop §6.0 di atas `DoajClient`. Jaringan hanya terjadi di dalam
klien; alat ini memvalidasi masukan dan memetakan galat ke kode kontrak.
"""

from __future__ import annotations

import time
from typing import Any

from app.services.doaj import DoajClient
from app.services.http import UpstreamError
from app.tools.envelope import INTERNAL, INVALID_INPUT, ToolError, failure, success

TOOL_NAME = "query_doaj"
_QUERY_KEYS = frozenset({"doi", "title", "year", "limit"})


async def query_doaj(
    payload: dict[str, Any],
    *,
    client: DoajClient,
) -> dict[str, Any]:
    """Jalankan kueri DOAJ; kembalikan amplop §6.0 dengan data §6.9."""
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
        return failure(TOOL_NAME, ToolError(INTERNAL, "Kueri DOAJ gagal."), started)


__all__ = ["TOOL_NAME", "query_doaj"]
