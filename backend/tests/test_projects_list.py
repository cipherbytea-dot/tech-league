"""Uji daftar proyek untuk Beranda: peran, filter, pencarian, paginasi."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from conftest import auth_headers
from httpx import AsyncClient

from app.db.models import (
    Finding,
    FindingStatus,
    Project,
    ProposalType,
    Run,
    RunStatus,
    Severity,
)


@pytest.mark.asyncio
async def test_peneliti_melihat_proyeknya_di_daftar(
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
    assert item["updated_at"].endswith("Z")
    assert item["awaiting_approval"] is False
    assert item["deadline_label"].endswith("WIB")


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


@pytest.mark.asyncio
async def test_daftar_proyek_memuat_badge_dokumen_dan_ringkasan_temuan(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    finding = Finding(
        id=uuid.uuid4(),
        run_id=dataset.run.id,
        code="MARGIN_KIRI",
        title="Margin kiri kurang dari 3 cm",
        description="Margin kiri naskah 2,54 cm.",
        severity=Severity.PENGGUGUR,
        confidence="pasti",
        evidence={"guide_page": 2, "draft_page": 3, "excerpt": "2,54 cm"},
        status=FindingStatus.OPEN,
        proposal=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    async with app.state.session_factory() as session:
        session.add(finding)
        await session.commit()

    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["document_badge"] == {
        "version_label": "v1",
        "format": "docx",
        "estimated": False,
    }
    assert item["finding_summary"] == "Margin kiri kurang dari 3 cm"


@pytest.mark.asyncio
async def test_daftar_proyek_mengurutkan_tenggat_null_terakhir(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    now = datetime.now(UTC)
    async with app.state.session_factory() as session:
        soon = Project(
            id=uuid.uuid4(),
            owner_id=dataset.owner.id,
            title="Proyek Tenggat Dekat",
            scheme_code="",
            scheme_name="",
            institution="Universitas Contoh",
            proposal_type=ProposalType.PENELITIAN,
            deadline_at=now + timedelta(days=2),
            status=dataset.project.status,
            created_at=now,
            updated_at=now,
        )
        no_deadline = Project(
            id=uuid.uuid4(),
            owner_id=dataset.owner.id,
            title="Proyek Tanpa Tenggat",
            scheme_code="",
            scheme_name="",
            institution="Universitas Contoh",
            proposal_type=ProposalType.PENELITIAN,
            deadline_at=None,
            status=dataset.project.status,
            created_at=now + timedelta(seconds=1),
            updated_at=now + timedelta(seconds=1),
        )
        session.add_all([soon, no_deadline])
        await session.commit()

    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    titles = [item["title"] for item in response.json()["items"]]
    assert titles.index("Proyek Tenggat Dekat") < titles.index("Proyek Tanpa Tenggat")


@pytest.mark.asyncio
async def test_daftar_proyek_tenggat_null_mengurutkan_created_at_terbaru(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    now = datetime.now(UTC)
    async with app.state.session_factory() as session:
        older = Project(
            id=uuid.uuid4(),
            owner_id=dataset.owner.id,
            title="Tanpa Tenggat Lama",
            scheme_code="",
            scheme_name="",
            institution="Universitas Contoh",
            proposal_type=ProposalType.PENELITIAN,
            deadline_at=None,
            status=dataset.project.status,
            created_at=now,
            updated_at=now,
        )
        newer = Project(
            id=uuid.uuid4(),
            owner_id=dataset.owner.id,
            title="Tanpa Tenggat Baru",
            scheme_code="",
            scheme_name="",
            institution="Universitas Contoh",
            proposal_type=ProposalType.PENELITIAN,
            deadline_at=None,
            status=dataset.project.status,
            created_at=now + timedelta(seconds=1),
            updated_at=now + timedelta(seconds=1),
        )
        session.add_all([older, newer])
        await session.commit()

    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    titles = [item["title"] for item in response.json()["items"]]
    assert titles.index("Tanpa Tenggat Baru") < titles.index("Tanpa Tenggat Lama")


@pytest.mark.asyncio
async def test_daftar_proyek_menandai_run_terbaru_menunggu_persetujuan(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    async with app.state.session_factory() as session:
        run = await session.get(Run, dataset.run.id)
        assert run is not None
        run.status = RunStatus.AWAITING_APPROVAL
        await session.commit()

    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["awaiting_approval"] is True


@pytest.mark.asyncio
async def test_detail_proyek_memuat_updated_at_dan_flag_persetujuan(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["updated_at"].endswith("Z")
    assert body["awaiting_approval"] is False
