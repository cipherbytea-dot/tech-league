"""Uji endpoint temuan §5.7: filter, urutan, paginasi, dan kepemilikan."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from conftest import auth_headers
from httpx import AsyncClient

from app.db.models import Confidence, Finding, FindingStatus, Severity


async def _seed_findings(app: Any) -> dict[str, uuid.UUID]:
    async with app.state.session_factory() as session:
        run_id = app.state.dataset.run.id
        now = datetime.now(UTC)
        first = Finding(
            id=uuid.uuid4(),
            run_id=run_id,
            code="CATATAN_AWAL",
            title="Catatan awal",
            description="Deskripsi awal.",
            severity=Severity.CATATAN,
            confidence=Confidence.MODEL,
            evidence={"guide_page": 2, "draft_page": None, "excerpt": "contoh"},
            status=FindingStatus.OPEN,
            proposal=None,
            created_at=now,
            updated_at=now,
        )
        second = Finding(
            id=uuid.uuid4(),
            run_id=run_id,
            code="MARGIN_KIRI_MIN",
            title="Margin kiri kurang",
            description="Margin kiri 2,54 cm.",
            severity=Severity.PENGGUGUR,
            confidence=Confidence.PASTI,
            evidence={
                "guide_page": 12,
                "draft_page": None,
                "draft_locator": {"section": 0, "paragraph": 7, "char": 0},
                "excerpt": "2,54 cm",
            },
            status=FindingStatus.OPEN,
            proposal={"action": "set_margin", "params": {"side": "left", "cm": 3.0}},
            created_at=now + timedelta(seconds=1),
            updated_at=now + timedelta(seconds=1),
        )
        session.add_all([first, second])
        await session.commit()
        return {"first": first.id, "second": second.id}


async def test_list_run_findings_orders_penggugur_first(app: Any, client: AsyncClient) -> None:
    ids = await _seed_findings(app)
    response = await client.get(
        f"/api/v1/runs/{app.state.dataset.run.id}/findings",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert [item["id"] for item in body["items"]] == [str(ids["second"]), str(ids["first"])]
    assert body["items"][0]["proposal"] == {
        "action": "set_margin",
        "params": {"side": "left", "cm": 3.0},
    }
    assert body["items"][1]["evidence"]["excerpt"] == "contoh"
    assert body["limit"] == 20
    assert body["offset"] == 0


async def test_list_run_findings_filters_by_severity_and_status(
    app: Any, client: AsyncClient
) -> None:
    await _seed_findings(app)
    response = await client.get(
        f"/api/v1/runs/{app.state.dataset.run.id}/findings",
        params={"severity": "penggugur", "status": "open", "confidence": "pasti"},
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["code"] == "MARGIN_KIRI_MIN"


async def test_get_finding_returns_single_payload_for_owner(app: Any, client: AsyncClient) -> None:
    ids = await _seed_findings(app)
    response = await client.get(
        f"/api/v1/findings/{ids['second']}",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(ids["second"])
    assert body["evidence"]["draft_locator"] == {"section": 0, "paragraph": 7, "char": 0}
    assert body["confidence"] == "pasti"


async def test_findings_hidden_from_non_owner(app: Any, client: AsyncClient) -> None:
    ids = await _seed_findings(app)
    headers = auth_headers(app, app.state.dataset.outsider)
    listing = await client.get(f"/api/v1/runs/{app.state.dataset.run.id}/findings", headers=headers)
    single = await client.get(f"/api/v1/findings/{ids['first']}", headers=headers)
    assert listing.status_code == 403
    assert single.status_code == 403


async def test_get_finding_missing_returns_404(app: Any, client: AsyncClient) -> None:
    response = await client.get(
        f"/api/v1/findings/{uuid.uuid4()}",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 404
