"""Uji endpoint temuan kontrak §5.7: daftar per run dan temuan tunggal.

Deterministik, tanpa jaringan. Temuan dibuat langsung di basis data uji.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from conftest import auth_headers
from httpx import AsyncClient

from app.db.models import Confidence, Finding, FindingStatus, Severity

BASE_TIME = datetime(2026, 12, 21, 8, 0, 0, tzinfo=UTC)


def _finding(run_id: uuid.UUID, code: str, *, index: int = 0) -> Finding:
    return Finding(
        id=uuid.uuid4(),
        run_id=run_id,
        code=code,
        title=f"Temuan {code}",
        description=f"Deskripsi temuan {code}.",
        severity=Severity.PENGGUGUR if index % 2 == 0 else Severity.CATATAN,
        confidence=Confidence.PASTI if index % 2 == 0 else Confidence.PERKIRAAN,
        evidence={
            "guide_page": 3 + index,
            "draft_page": 2 + index,
            "draft_locator": {"section": 0, "paragraph": index, "char": 0},
            "excerpt": f"potongan bukti {code}",
        },
        status=FindingStatus.OPEN,
        proposal={"action": "review_number", "params": {"field": "x"}} if index % 2 == 0 else None,
        created_at=BASE_TIME,
        updated_at=BASE_TIME,
    )


async def _seed(app: Any, findings: list[Finding]) -> None:
    async with app.state.session_factory() as session:
        session.add_all(findings)
        await session.commit()


@pytest.mark.asyncio
async def test_daftar_temuan_mengembalikan_bukti_lengkap(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    await _seed(app, [_finding(run.id, "A", index=0)])

    response = await client.get(
        f"/api/v1/runs/{run.id}/findings",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["limit"] == 20
    assert body["offset"] == 0
    item = body["items"][0]
    assert item["code"] == "A"
    assert item["severity"] == "penggugur"
    assert item["confidence"] == "pasti"
    assert item["status"] == "open"
    assert item["evidence"]["guide_page"] == 3
    assert item["evidence"]["draft_page"] == 2
    assert item["evidence"]["excerpt"] == "potongan bukti A"
    assert item["proposal"] == {"action": "review_number", "params": {"field": "x"}}


@pytest.mark.asyncio
async def test_daftar_temuan_mengurutkan_penggugur_terlebih_dulu(
    app: Any, client: AsyncClient
) -> None:
    run = app.state.dataset.run
    catatan = _finding(run.id, "CATATAN", index=1)  # severity catatan
    catatan.severity = Severity.CATATAN
    penggugur = _finding(run.id, "PENGGUGUR", index=0)  # severity penggugur
    await _seed(app, [catatan, penggugur])

    response = await client.get(
        f"/api/v1/runs/{run.id}/findings",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    severities = [item["severity"] for item in response.json()["items"]]
    assert severities == ["penggugur", "catatan"]


@pytest.mark.asyncio
async def test_daftar_temuan_menyaring_berdasarkan_filter(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    a = _finding(run.id, "A", index=0)  # penggugur, pasti, open
    b = _finding(run.id, "B", index=1)  # catatan, perkiraan, open
    b.status = FindingStatus.ACCEPTED
    await _seed(app, [a, b])
    headers = auth_headers(app, app.state.dataset.owner)

    by_severity = await client.get(
        f"/api/v1/runs/{run.id}/findings",
        params={"severity": "penggugur"},
        headers=headers,
    )
    assert [item["code"] for item in by_severity.json()["items"]] == ["A"]

    by_status = await client.get(
        f"/api/v1/runs/{run.id}/findings",
        params={"status": "accepted"},
        headers=headers,
    )
    assert [item["code"] for item in by_status.json()["items"]] == ["B"]

    by_confidence = await client.get(
        f"/api/v1/runs/{run.id}/findings",
        params={"confidence": "perkiraan"},
        headers=headers,
    )
    assert [item["code"] for item in by_confidence.json()["items"]] == ["B"]


@pytest.mark.asyncio
async def test_daftar_temuan_menghormati_paginasi(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    await _seed(app, [_finding(run.id, f"K{i}", index=i) for i in range(3)])
    headers = auth_headers(app, app.state.dataset.owner)

    page = await client.get(
        f"/api/v1/runs/{run.id}/findings",
        params={"limit": 2, "offset": 1},
        headers=headers,
    )

    body = page.json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert body["offset"] == 1
    assert len(body["items"]) == 2


@pytest.mark.asyncio
async def test_daftar_temuan_run_tidak_ada_empat_empat(app: Any, client: AsyncClient) -> None:
    response = await client.get(
        f"/api/v1/runs/{uuid.uuid4()}/findings",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_daftar_temuan_pengguna_lain_dilarang(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    response = await client.get(
        f"/api/v1/runs/{run.id}/findings",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_temuan_tunggal_mengembalikan_bukti(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    finding = _finding(run.id, "TUNGGAL", index=0)
    await _seed(app, [finding])

    response = await client.get(
        f"/api/v1/findings/{finding.id}",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(finding.id)
    assert body["code"] == "TUNGGAL"
    assert body["evidence"]["excerpt"] == "potongan bukti TUNGGAL"
    assert body["evidence"]["guide_page"] == 3
    assert body["ai_note"] is None


@pytest.mark.asyncio
async def test_temuan_tunggal_menyertakan_ai_note(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    finding = _finding(run.id, "CATATAN_AI", index=1)
    finding.ai_note = "Penjelasan model untuk temuan ini."
    await _seed(app, [finding])

    response = await client.get(
        f"/api/v1/findings/{finding.id}",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    assert response.json()["ai_note"] == "Penjelasan model untuk temuan ini."


@pytest.mark.asyncio
async def test_temuan_tunggal_tidak_ada_empat_empat(app: Any, client: AsyncClient) -> None:
    response = await client.get(
        f"/api/v1/findings/{uuid.uuid4()}",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_temuan_tunggal_pengguna_lain_dilarang(app: Any, client: AsyncClient) -> None:
    run = app.state.dataset.run
    finding = _finding(run.id, "RAHASIA", index=0)
    await _seed(app, [finding])

    response = await client.get(
        f"/api/v1/findings/{finding.id}",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
