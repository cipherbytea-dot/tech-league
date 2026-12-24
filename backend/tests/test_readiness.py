"""Uji endpoint kesiapan (readiness) dan pelacak tenggat (Fase 3.5).

Waktu dibekukan lewat dependensi ``get_now`` supaya hitung mundur deterministik.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from conftest import auth_headers
from httpx import AsyncClient

from app.api.deps import get_now
from app.db.models import Project, ProjectStatus, Run, RunStatus
from app.services.run_view import days_remaining_wib, deadline_label, deadline_state

NOW = datetime(2026, 12, 13, 8, 30, tzinfo=UTC)
DEADLINE = datetime(2026, 12, 31, 16, 59, tzinfo=UTC)


@pytest.fixture
def frozen_clock(app: Any) -> Iterator[None]:
    """Timpa dependensi waktu dengan ``NOW`` selama satu uji."""
    app.dependency_overrides[get_now] = lambda: NOW
    yield
    app.dependency_overrides.pop(get_now, None)


async def _create_project(
    app: Any,
    dataset: Any,
    *,
    deadline_at: datetime | None,
    status: ProjectStatus = ProjectStatus.CHECKING,
    with_run: bool = False,
) -> uuid.UUID:
    """Simpan satu proyek uji; kembalikan id supaya tidak memakai objek detached."""
    project_id = uuid.uuid4()
    async with app.state.session_factory() as session:
        session.add(
            Project(
                id=project_id,
                owner_id=dataset.owner.id,
                title="Proyek Uji Tenggat",
                scheme_code="PDP-2026",
                scheme_name="Penelitian Dosen Pemula 2026",
                institution="Universitas Contoh",
                deadline_at=deadline_at,
                status=status,
                goal="Periksa proposal.",
                created_at=NOW,
                updated_at=NOW,
            )
        )
        if with_run:
            session.add(
                Run(
                    id=uuid.uuid4(),
                    project_id=project_id,
                    goal="Periksa proposal.",
                    status=RunStatus.AWAITING_APPROVAL,
                    penggugur_open=3,
                    catatan_open=5,
                    readiness_score=15,
                    created_by=dataset.owner.id,
                    created_at=NOW,
                )
            )
        await session.commit()
    return project_id


def test_deadline_state_on_track() -> None:
    """Lebih dari 7 hari tersisa -> on_track."""
    assert deadline_state(8) == "on_track"


def test_deadline_state_close() -> None:
    """1-7 hari tersisa -> close, termasuk batas 7 dan 1."""
    assert deadline_state(7) == "close"
    assert deadline_state(1) == "close"


def test_deadline_state_overdue() -> None:
    """0 atau negatif hari tersisa -> overdue."""
    assert deadline_state(0) == "overdue"
    assert deadline_state(-2) == "overdue"


def test_hitung_mundur_memakai_wib() -> None:
    """Tenggat 31 Des 2026 23.59 WIB dibulatkan ke atas dari waktu beku."""
    assert days_remaining_wib(DEADLINE, NOW) == 19
    assert deadline_label(DEADLINE) == "31 Des 2026, 23.59 WIB"


@pytest.mark.asyncio
async def test_readiness_dengan_run(app: Any, client: AsyncClient, frozen_clock: None) -> None:
    """Proyek dengan run aktif mengembalikan hitungan dan status tenggat WIB."""
    dataset = app.state.dataset
    project_id = await _create_project(app, dataset, deadline_at=DEADLINE, with_run=True)

    response = await client.get(
        f"/api/v1/projects/{project_id}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()

    assert body["project_id"] == str(project_id)
    assert body["latest_run_id"] is not None
    assert body["penggugur_open"] == 3
    assert body["catatan_open"] == 5
    assert body["readiness_score"] == 15
    assert body["deadline_at"] == "2026-12-31T16:59:00Z"
    assert body["deadline_label"] == "31 Des 2026, 23.59 WIB"
    assert body["days_remaining_wib"] == 19
    assert body["deadline_state"] == "on_track"
    assert body["status"] == "checking"


@pytest.mark.asyncio
async def test_readiness_tenggat_dekat(app: Any, client: AsyncClient, frozen_clock: None) -> None:
    """Tenggat 5 hari lagi berstatus close."""
    dataset = app.state.dataset
    project_id = await _create_project(
        app,
        dataset,
        deadline_at=NOW + timedelta(days=5),
        with_run=True,
    )

    response = await client.get(
        f"/api/v1/projects/{project_id}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    body = response.json()
    assert body["days_remaining_wib"] == 5
    assert body["deadline_state"] == "close"


@pytest.mark.asyncio
async def test_readiness_tenggat_terlewat(
    app: Any, client: AsyncClient, frozen_clock: None
) -> None:
    """Tenggat yang sudah lewat berstatus overdue dengan sisa hari negatif."""
    dataset = app.state.dataset
    project_id = await _create_project(
        app,
        dataset,
        deadline_at=NOW - timedelta(days=2),
        with_run=True,
    )

    response = await client.get(
        f"/api/v1/projects/{project_id}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    body = response.json()
    assert body["days_remaining_wib"] == -2
    assert body["deadline_state"] == "overdue"


@pytest.mark.asyncio
async def test_readiness_tanpa_run(app: Any, client: AsyncClient, frozen_clock: None) -> None:
    """Proyek tanpa run mengembalikan nilai nol dan status draft."""
    dataset = app.state.dataset
    project_id = await _create_project(
        app,
        dataset,
        deadline_at=DEADLINE,
        status=ProjectStatus.DRAFT,
    )

    response = await client.get(
        f"/api/v1/projects/{project_id}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()

    assert body["project_id"] == str(project_id)
    assert body["latest_run_id"] is None
    assert body["penggugur_open"] == 0
    assert body["catatan_open"] == 0
    assert body["readiness_score"] is None
    assert body["days_remaining_wib"] == 19
    assert body["deadline_state"] == "on_track"
    assert body["status"] == "draft"


@pytest.mark.asyncio
async def test_readiness_pengguna_lain_dilarang(
    app: Any, client: AsyncClient, frozen_clock: None
) -> None:
    """Pengguna lain tidak bisa mengakses readiness proyek milik orang lain."""
    dataset = app.state.dataset
    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}/readiness",
        headers=auth_headers(app, dataset.outsider),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_readiness_proyek_tidak_ditemukan(
    app: Any, client: AsyncClient, frozen_clock: None
) -> None:
    """Proyek yang tidak ada mengembalikan 404."""
    dataset = app.state.dataset
    response = await client.get(
        f"/api/v1/projects/{uuid.uuid4()}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_daftar_proyek_memuat_deadline_state(
    app: Any, client: AsyncClient, frozen_clock: None
) -> None:
    """Daftar proyek menyertakan deadline_state per baris untuk Beranda."""
    dataset = app.state.dataset
    project_id = await _create_project(app, dataset, deadline_at=DEADLINE)

    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    items = {item["id"]: item for item in response.json()["items"]}
    item = items[str(project_id)]
    assert item["days_remaining_wib"] == 19
    assert item["deadline_state"] == "on_track"
    assert item["deadline_label"] == "31 Des 2026, 23.59 WIB"


@pytest.mark.asyncio
async def test_readiness_tanpa_tenggat_mengembalikan_null(
    app: Any,
    client: AsyncClient,
    frozen_clock: None,
) -> None:
    """Proyek tanpa tenggat mengembalikan medan tenggat null tanpa galat."""
    dataset = app.state.dataset
    project_id = await _create_project(
        app,
        dataset,
        deadline_at=None,
        with_run=True,
    )

    response = await client.get(
        f"/api/v1/projects/{project_id}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["deadline_at"] is None
    assert body["deadline_label"] is None
    assert body["days_remaining_wib"] is None
    assert body["deadline_state"] is None
    assert body["readiness_score"] == 15
