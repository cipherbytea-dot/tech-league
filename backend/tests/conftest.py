"""Perkakas uji: tape respons dan transport palsu tanpa jaringan."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"
FROZEN_NOW = "2026-12-13T08:30:00Z"


def load_tape(relative: str) -> dict[str, Any]:
    """Baca satu tape sintetis dari ``fixtures/api``."""
    return json.loads((FIXTURES / relative).read_text(encoding="utf-8"))


def tape_response(relative: str) -> httpx.Response:
    """Ubah tape menjadi respons httpx dengan status dan badan aslinya."""
    tape = load_tape(relative)
    return httpx.Response(
        status_code=tape["response"]["status"],
        json=tape["response"]["body"],
    )


def tape_handler(
    relative: str,
    calls: list[httpx.Request] | None = None,
) -> Callable[[httpx.Request], httpx.Response]:
    """Handler MockTransport yang selalu membalas satu tape."""

    def handler(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(request)
        return tape_response(relative)

    return handler


def mock_client(
    handler: Callable[[httpx.Request], httpx.Response],
) -> httpx.AsyncClient:
    """Klien httpx dengan transport palsu, tanpa soket keluar."""
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))
