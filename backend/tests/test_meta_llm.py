"""Uji endpoint status model AI dan health-check startup."""

from __future__ import annotations

from typing import Any

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_meta_llm_tanpa_autentikasi_mengembalikan_status_default(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/v1/meta/llm")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {
        "llm": {
            "configured": False,
            "reachable": None,
            "last_error": None,
            "checked_at": None,
        }
    }


@pytest.mark.asyncio
async def test_meta_llm_membaca_hasil_healthcheck_terakhir(
    app: Any,
    client: AsyncClient,
) -> None:
    app.state.llm_health = {
        "configured": True,
        "reachable": False,
        "last_error": "UPSTREAM_TIMEOUT",
        "checked_at": "2026-12-22T08:00:00Z",
    }

    response = await client.get("/api/v1/meta/llm")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["llm"] == {
        "configured": True,
        "reachable": False,
        "last_error": "UPSTREAM_TIMEOUT",
        "checked_at": "2026-12-22T08:00:00Z",
    }
