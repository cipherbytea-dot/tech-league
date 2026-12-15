"""Uji endpoint kesiapan (readiness) untuk pelacak tenggat (Fase 3.5)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from conftest import auth_headers
from httpx import AsyncClient

from app.services.run_view import days_remaining_wib, deadline_state

NOW = datetime(2026, 12, 13, 8, 30, tzinfo=UTC)


def test_deadline_state_on_track() -> None:
    """Lebih dari 7 hari tersisa -> on_track."""
    deadline = NOW + timedelta(days=10)
    assert days_remaining_wib(deadline, NOW) == 10
    assert deadline_state(10) == "on_track"


def test_deadline_state_close() -> None:
    """1-7 hari tersisa -> close."""
    deadline = NOW + timedelta(days=5)
    assert days_remaining_wib(deadline, NOW) == 5
    assert deadline_state(5) == "close"


def test_deadline_state_overdue() -> None:
    """0 atau negatif hari tersisa -> overdue."""
    deadline = NOW - timedelta(days=2)
    assert days_remaining_wib(deadline, NOW) <= 0
    assert deadline_state(-2) == "overdue"
    assert deadline_state(0) == "overdue"


@pytest.mark.asyncio
async def test_readiness_dengan_run_aktif(app: Any, client: AsyncClient) -> None:
    """Proyek dengan run aktif mengembalikan detail kesiapan lengkap."""
    dataset = app.state.dataset
    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()

    assert body["project_id"] == str(dataset.project.id)
    assert body["latest_run_id"] == str(dataset.run.id)
    assert body["penggugur_open"] == 3
    assert body["catatan_open"] == 5
    assert body["readiness_score"] == 15
    assert body["deadline_at"].endswith("Z")
    assert body["deadline_label"].endswith("WIB")
    assert body["days_remaining_wib"] > 0
    assert body["deadline_state"] == "on_track"
    assert body["status"] == "checking"


@pytest.mark.asyncio
async def test_readiness_tanpa_run(app: Any, client: AsyncClient) -> None:
    """Proyek tanpa run mengembalikan nilai nol dan status draft."""
    import uuid

    dataset = app.state.dataset

    # Buat proyek baru tanpa run
    from app.db.models import Project, ProjectStatus

    async with app.state.session_factory() as session:
        new_project = Project(
            id=uuid.uuid4(),
            owner_id=dataset.owner.id,
            title="Proyek Baru",
            scheme_code="PDP-2026",
            scheme_name="Penelitian Dosen Pemula 2026",
            institution="Universitas Contoh",
            deadline_at=NOW + timedelta(days=10),
            status=ProjectStatus.DRAFT,
            goal="Periksa proposal.",
            created_at=NOW,
            updated_at=NOW,
        )
        session.add(new_project)
        await session.commit()

    response = await client.get(
        f"/api/v1/projects/{new_project.id}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()

    assert body["project_id"] == str(new_project.id)
    assert body["latest_run_id"] is None
    assert body["penggugur_open"] == 0
    assert body["catatan_open"] == 0
    assert body["readiness_score"] is None
    assert body["deadline_state"] == "on_track"
    assert body["status"] == "draft"


@pytest.mark.asyncio
async def test_readiness_terlewat(app: Any, client: AsyncClient) -> None:
    """Proyek dengan tenggat terlewat mengembalikan deadline_state overdue."""
    import uuid

    dataset = app.state.dataset

    from app.db.models import Project, ProjectStatus

    async with app.state.session_factory() as session:
        overdue_project = Project(
            id=uuid.uuid4(),
            owner_id=dataset.owner.id,
            title="Proyek Terlewat",
            scheme_code="PDP-2026",
            scheme_name="Penelitian Dosen Pemula 2026",
            institution="Universitas Contoh",
            deadline_at=NOW - timedelta(days=2),
            status=ProjectStatus.CHECKING,
            goal="Periksa proposal.",
            created_at=NOW,
            updated_at=NOW,
        )
        session.add(overdue_project)
        await session.commit()

    response = await client.get(
        f"/api/v1/projects/{overdue_project.id}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()

    assert body["days_remaining_wib"] <= 0
    assert body["deadline_state"] == "overdue"


@pytest.mark.asyncio
async def test_readiness_pengguna_lain_dilarang(app: Any, client: AsyncClient) -> None:
    """Pengguna lain tidak bisa mengakses readiness proyek milik orang lain."""
    dataset = app.state.dataset
    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}/readiness",
        headers=auth_headers(app, dataset.outsider),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_readiness_proyek_tidak_ditemukan(app: Any, client: AsyncClient) -> None:
    """Proyek yang tidak ada mengembalikan 404."""
    import uuid

    dataset = app.state.dataset
    response = await client.get(
        f"/api/v1/projects/{uuid.uuid4()}/readiness",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 404
