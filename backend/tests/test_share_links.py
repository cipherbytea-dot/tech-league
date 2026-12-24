"""Uji deterministik tautan baca-saja tanpa login (kontrak §5.12 dan §10).

Seluruh data sintetis; tidak ada jaringan atau model AI.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa
from conftest import auth_headers
from httpx import AsyncClient

from app.db.models import (
    AuditLog,
    Confidence,
    Finding,
    Project,
    ProjectStatus,
    Reference,
    Severity,
    ShareLink,
)
from app.services.rate_limit import SlidingWindowLimiter
from app.services.share_links import hash_share_token

BASE = "/api/v1"


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def _headers(app, key: str = "share-key-0001") -> dict[str, str]:
    headers = auth_headers(app, app.state.dataset.owner)
    headers["Idempotency-Key"] = key
    return headers


async def _create(
    client: AsyncClient,
    app,
    *,
    key: str = "share-key-0001",
    body: dict | None = None,
):
    return await client.post(
        f"{BASE}/projects/{app.state.dataset.project.id}/share-links",
        headers=_headers(app, key),
        json=body if body is not None else {},
    )


@pytest.mark.asyncio
async def test_buat_tautan_mengembalikan_token_sekali_dan_menyimpan_hash(
    client: AsyncClient, app
) -> None:
    response = await _create(client, app)

    assert response.status_code == 201
    body = response.json()
    token = body["token"]
    assert body["url"].startswith("http://localhost:3000/share/")
    assert body["url"].endswith(token)
    assert _parse(body["expires_at"]) > datetime.now(UTC)

    async with app.state.session_factory() as session:
        link = await session.get(ShareLink, uuid.UUID(body["id"]))
        assert link is not None
        assert link.token_hash == hash_share_token(token)
        assert link.token_hash != token
        audit = await session.scalar(
            sa.select(AuditLog.action).where(AuditLog.action == "share.created")
        )
        assert audit == "share.created"

    listing = await client.get(
        f"{BASE}/projects/{app.state.dataset.project.id}/share-links",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert listing.status_code == 200
    data = listing.json()
    assert data["total"] == 1
    item = data["items"][0]
    assert set(item) == {"id", "expires_at", "revoked_at", "created_at"}
    assert "token" not in item
    assert token not in listing.text


@pytest.mark.asyncio
@pytest.mark.parametrize("days", [0, 31])
async def test_masa_berlaku_di_luar_batas_ditolak(client: AsyncClient, app, days: int) -> None:
    response = await _create(client, app, body={"expires_in_days": days})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_masa_berlaku_dibatasi_retensi_proyek(client: AsyncClient, app) -> None:
    one_day = await _create(client, app, key="share-key-0001", body={"expires_in_days": 1})
    thirty_days = await _create(client, app, key="share-key-0002", body={"expires_in_days": 30})

    assert one_day.status_code == 201
    assert thirty_days.status_code == 201
    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        retention = project.retention_expires_at.replace(tzinfo=UTC)
    one_day_expiry = _parse(one_day.json()["expires_at"])
    thirty_day_expiry = _parse(thirty_days.json()["expires_at"])
    assert timedelta(hours=23) < one_day_expiry - datetime.now(UTC) < timedelta(hours=25)
    assert thirty_day_expiry == retention


@pytest.mark.asyncio
async def test_idempotensi_memutar_ulang_tautan_tanpa_efek_ganda(client: AsyncClient, app) -> None:
    first = await _create(client, app, key="share-key-0001", body={"expires_in_days": 5})
    second = await _create(client, app, key="share-key-0001", body={"expires_in_days": 5})
    conflict = await _create(client, app, key="share-key-0001", body={"expires_in_days": 6})

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json() == second.json()
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    async with app.state.session_factory() as session:
        count = await session.scalar(sa.select(sa.func.count()).select_from(ShareLink))
        assert count == 1


@pytest.mark.asyncio
async def test_hanya_pemilik_dapat_mengelola_tautan(client: AsyncClient, app) -> None:
    outsider = auth_headers(app, app.state.dataset.outsider)
    project_id = app.state.dataset.project.id
    create_body = await client.post(
        f"{BASE}/projects/{project_id}/share-links",
        headers={**outsider, "Idempotency-Key": "share-key-0001"},
        json={},
    )
    assert create_body.status_code == 403
    list_body = await client.get(f"{BASE}/projects/{project_id}/share-links", headers=outsider)
    assert list_body.status_code == 403

    created = await _create(client, app)
    link_id = created.json()["id"]
    forbidden = await client.delete(f"{BASE}/share-links/{link_id}", headers=outsider)
    assert forbidden.status_code == 403
    allowed = await client.delete(
        f"{BASE}/share-links/{link_id}",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert allowed.status_code == 204


@pytest.mark.asyncio
async def test_tautan_publik_menyembunyikan_kutipan_dan_data_sensitif(
    client: AsyncClient, app
) -> None:
    dataset = app.state.dataset
    async with app.state.session_factory() as session:
        session.add(
            Finding(
                id=uuid.uuid4(),
                run_id=dataset.run.id,
                code="MARGIN_KIRI_MIN",
                title="Margin kiri kurang",
                description="Margin kiri di bawah batas panduan.",
                severity=Severity.PENGGUGUR,
                confidence=Confidence.PASTI,
                evidence={
                    "guide_page": 12,
                    "draft_page": 4,
                    "excerpt": "kutipan rahasia proposal",
                },
            )
        )
        session.add(
            Reference(
                id=uuid.uuid4(),
                project_id=dataset.project.id,
                raw_text="daftar pustaka rahasia penulis",
                raw_hash="b" * 64,
                title="Judul Artikel Uji",
                authors="Penulis Uji",
                year=2021,
            )
        )
        await session.commit()

    created = await _create(client, app)
    token = created.json()["token"]
    response = await client.get(f"{BASE}/share/{token}")

    assert response.status_code == 200
    assert response.headers["X-Robots-Tag"] == "noindex"
    body = response.json()
    assert body["project"]["title"] == "Proposal Uji Panel"
    assert body["project"]["scheme_name"] == "Penelitian Dosen Pemula (2026)"
    assert body["readiness"] == {
        "penggugur_open": 3,
        "catatan_open": 5,
        "readiness_score": 15,
    }
    finding = body["findings"][0]
    assert finding["code"] == "MARGIN_KIRI_MIN"
    assert finding["evidence"] == {"guide_page": 12, "draft_page": 4}
    assert body["references"] == [
        {
            "title": "Judul Artikel Uji",
            "authors": "Penulis Uji",
            "year": 2021,
            "status": "review",
            "verified_via": None,
        }
    ]
    assert "bukan keputusan resmi" in body["disclaimer"]
    assert "kutipan rahasia proposal" not in response.text
    assert "daftar pustaka rahasia penulis" not in response.text
    assert "peneliti@telisik.example" not in response.text
    assert token not in response.text


@pytest.mark.asyncio
async def test_tautan_dicabut_410_dan_kedaluwarsa_atau_asing_404(client: AsyncClient, app) -> None:
    owner = auth_headers(app, app.state.dataset.owner)
    created = await _create(client, app, key="share-key-0001")
    token = created.json()["token"]
    link_id = created.json()["id"]

    revoked = await client.delete(f"{BASE}/share-links/{link_id}", headers=owner)
    assert revoked.status_code == 204
    gone = await client.get(f"{BASE}/share/{token}")
    assert gone.status_code == 410
    assert gone.json()["error"]["code"] == "GONE"

    async with app.state.session_factory() as session:
        audit = await session.scalar(
            sa.select(AuditLog.action).where(AuditLog.action == "share.revoked")
        )
        assert audit == "share.revoked"

    second = await _create(client, app, key="share-key-0002")
    second_token = second.json()["token"]
    async with app.state.session_factory() as session:
        link = await session.get(ShareLink, uuid.UUID(second.json()["id"]))
        link.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        await session.commit()
    expired = await client.get(f"{BASE}/share/{second_token}")
    assert expired.status_code == 404
    assert expired.json()["error"]["code"] == "NOT_FOUND"

    unknown = await client.get(f"{BASE}/share/token-yang-tidak-ada")
    assert unknown.status_code == 404


@pytest.mark.asyncio
async def test_batas_laju_per_token(client: AsyncClient, app) -> None:
    created = await _create(client, app)
    token = created.json()["token"]
    app.state.share_limiter = SlidingWindowLimiter(1, 60.0)

    first = await client.get(f"{BASE}/share/{token}")
    second = await client.get(f"{BASE}/share/{token}")

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMITED"
    assert int(second.headers["Retry-After"]) >= 1


@pytest.mark.asyncio
async def test_hapus_proyek_menghapus_tautan(client: AsyncClient, app) -> None:
    created = await _create(client, app)
    token = created.json()["token"]

    deleted = await client.delete(
        f"{BASE}/projects/{app.state.dataset.project.id}",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert deleted.status_code == 204
    async with app.state.session_factory() as session:
        count = await session.scalar(sa.select(sa.func.count()).select_from(ShareLink))
        assert count == 0
    gone = await client.get(f"{BASE}/share/{token}")
    assert gone.status_code == 404


@pytest.mark.asyncio
async def test_tautan_proyek_tanpa_tenggat_mengembalikan_label_null(
    client: AsyncClient,
    app,
) -> None:
    owner = app.state.dataset.owner
    now = datetime.now(UTC)
    async with app.state.session_factory() as session:
        project = Project(
            id=uuid.uuid4(),
            owner_id=owner.id,
            title="Proyek Tanpa Tenggat Publik",
            scheme_code="",
            scheme_name="",
            institution="Universitas Contoh",
            deadline_at=None,
            status=ProjectStatus.DRAFT,
            created_at=now,
            updated_at=now,
        )
        session.add(project)
        await session.commit()

    created = await client.post(
        f"{BASE}/projects/{project.id}/share-links",
        headers=_headers(app, "share-key-tanpa-tenggat"),
        json={},
    )
    assert created.status_code == 201
    token = created.json()["token"]

    response = await client.get(f"{BASE}/share/{token}")

    assert response.status_code == 200
    body = response.json()
    assert body["project"]["title"] == "Proyek Tanpa Tenggat Publik"
    assert body["project"]["scheme_name"] == ""
    assert body["project"]["deadline_label"] is None
