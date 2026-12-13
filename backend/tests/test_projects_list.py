"""Uji daftar proyek untuk Beranda: peran, filter, pencarian, paginasi."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import auth_headers
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_pengusul_melihat_proyeknya_di_daftar(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["limit"] == 20
    assert body["offset"] == 0
    item = body["items"][0]
    assert item["id"] == str(dataset.project.id)
    assert item["title"] == "Proposal Uji Panel"
    assert item["readiness_score"] == 15
    assert item["penggugur_open"] == 3
    assert item["latest_run_id"] == str(dataset.run.id)
    assert item["deadline_label"].endswith("WIB")


@pytest.mark.asyncio
async def test_peninjau_melihat_proyek_yang_ditugaskan(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(app, dataset.reviewer),
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


@pytest.mark.asyncio
async def test_pengguna_lain_mendapat_daftar_kosong(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(app, dataset.outsider),
    )

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


@pytest.mark.asyncio
async def test_filter_status_dan_pencarian(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    headers = auth_headers(app, dataset.owner)

    checking = await client.get(
        "/api/v1/projects",
        params={"status": "checking"},
        headers=headers,
    )
    other = await client.get(
        "/api/v1/projects",
        params={"status": "needs_revision"},
        headers=headers,
    )
    by_scheme = await client.get(
        "/api/v1/projects",
        params={"q": "pemula"},
        headers=headers,
    )
    missing = await client.get(
        "/api/v1/projects",
        params={"q": "tidak ada"},
        headers=headers,
    )

    assert checking.json()["total"] == 1
    assert other.json()["total"] == 0
    assert by_scheme.json()["total"] == 1
    assert missing.json()["total"] == 0


@pytest.mark.asyncio
async def test_paginasi_membatasi_item_tetapi_total_tetap(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    response = await client.get(
        "/api/v1/projects",
        params={"limit": 1, "offset": 0},
        headers=auth_headers(app, dataset.owner),
    )

    body = response.json()
    assert len(body["items"]) == 1
    assert body["limit"] == 1
    assert body["total"] == 1
