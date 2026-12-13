"""Uji endpoint run, event, SSE, dan pembatalan."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from conftest import auth_headers
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_pemilik_melihat_ringkasan_run(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    response = await client.get(
        f"/api/v1/runs/{run.id}",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(run.id)
    assert body["status"] == "running"
    assert body["penggugur_open"] == 3
    assert body["readiness_score"] == 15
    assert body["plan"][1]["action"] == "query_crossref"
    assert body["error"] is None


@pytest.mark.asyncio
async def test_peninjau_ditugaskan_boleh_melihat_run(
    app: Any,
    client: AsyncClient,
) -> None:
    run = app.state.dataset.run
    response = await client.get(
        f"/api/v1/runs/{run.id}",
        headers=auth_headers(app, app.state.dataset.reviewer),
    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_pengguna_lain_dilarang(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    response = await client.get(
        f"/api/v1/runs/{run.id}",
        headers=auth_headers(app, app.state.dataset.outsider),
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_run_tidak_ada_empat_empat(app: Any, client: AsyncClient) -> None:
    response = await client.get(
        f"/api/v1/runs/{uuid.uuid4()}",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_daftar_event_menghormati_after_seq(
    app: Any,
    client: AsyncClient,
) -> None:
    run = app.state.dataset.run
    headers = auth_headers(app, app.state.dataset.owner)

    response = await client.get(
        f"/api/v1/runs/{run.id}/events",
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert [item["seq"] for item in body["items"]] == [1, 2, 3]
    assert body["total"] == 3

    filtered = await client.get(
        f"/api/v1/runs/{run.id}/events",
        params={"after_seq": 2},
        headers=headers,
    )
    assert [item["seq"] for item in filtered.json()["items"]] == [3]
    assert filtered.json()["total"] == 1


@pytest.mark.asyncio
async def test_last_event_id_dipakai_tanpa_after_seq(
    app: Any,
    client: AsyncClient,
) -> None:
    run = app.state.dataset.run
    response = await client.get(
        f"/api/v1/runs/{run.id}/events",
        headers={
            **auth_headers(app, app.state.dataset.owner),
            "Last-Event-ID": "1",
        },
    )

    assert [item["seq"] for item in response.json()["items"]] == [2, 3]


@pytest.mark.asyncio
async def test_sse_mengirim_bingkai_lalu_menutup_run_terminal(
    app: Any,
    client: AsyncClient,
) -> None:
    run = app.state.dataset.terminal_run
    frames: list[str] = []

    async with client.stream(
        "GET",
        f"/api/v1/runs/{run.id}/events",
        params={"stream": "true"},
        headers=auth_headers(app, app.state.dataset.owner),
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        async for chunk in response.aiter_text():
            frames.append(chunk)

    body = "".join(frames)
    assert "id: 1" in body
    assert "event: run_event" in body
    assert '"status":"completed"' in body


@pytest.mark.asyncio
async def test_pemilik_membatalkan_run_dan_event_status(
    app: Any,
    client: AsyncClient,
) -> None:
    run = app.state.dataset.run
    headers = auth_headers(app, app.state.dataset.owner)

    response = await client.post(
        f"/api/v1/runs/{run.id}/cancel",
        headers=headers,
    )

    assert response.status_code == 202
    assert response.json() == {"run_id": str(run.id), "status": "cancelled"}

    detail = await client.get(f"/api/v1/runs/{run.id}", headers=headers)
    assert detail.json()["status"] == "cancelled"
    assert detail.json()["finished_at"] is not None

    events = await client.get(f"/api/v1/runs/{run.id}/events", headers=headers)
    last = events.json()["items"][-1]
    assert last["type"] == "status"
    assert last["payload"] == {"status": "cancelled"}

    project = await client.get(
        f"/api/v1/projects/{app.state.dataset.project.id}",
        headers=headers,
    )
    assert project.json()["status"] == "needs_revision"


@pytest.mark.asyncio
async def test_peninjau_dilarang_membatalkan(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    response = await client.post(
        f"/api/v1/runs/{run.id}/cancel",
        headers=auth_headers(app, app.state.dataset.reviewer),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_run_terminal_tidak_bisa_dibatalkan(
    app: Any,
    client: AsyncClient,
) -> None:
    run = app.state.dataset.terminal_run
    response = await client.post(
        f"/api/v1/runs/{run.id}/cancel",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "RUN_NOT_ACTIVE"


@pytest.mark.asyncio
async def test_uuid_tidak_valid_memakai_amplop_galat(
    app: Any,
    client: AsyncClient,
) -> None:
    response = await client.get(
        "/api/v1/runs/bukan-uuid",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["request_id"]
