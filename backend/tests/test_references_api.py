"""Uji endpoint referensi dan ringkasan proyek (subfase 3.1)."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import FIXTURES, auth_headers

from app.db.models import Reference, ReferenceStatus, VerificationAttempt, VerifiedVia
from app.services.reference_store import save_outcome
from app.services.reference_verification import (
    Attempt,
    ReferenceQuery,
    VerificationOutcome,
    metadata_match,
)
from app.services.run_view import readiness_score

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
CASES = {item["id"]: item for item in MANIFEST["reference_cases"]}


def _query(case_id: str) -> ReferenceQuery:
    case = CASES[case_id]
    return ReferenceQuery(
        raw_text=str(case["raw_text"]),
        doi=str(case["doi"]),
        title=str(case["title"]),
        authors=str(case["authors"]),
        year=int(str(case["year"])),
        journal=str(case["journal"]),
    )


async def _seed(app: Any) -> None:
    dataset = app.state.dataset
    outcomes = {
        "ref-01": VerificationOutcome(
            status=ReferenceStatus.VERIFIED,
            verified_via=VerifiedVia.CROSSREF,
            metadata_match={"title": 1.0, "authors": 1.0, "journal": 1.0, "year_match": True},
            attempts=(
                Attempt(
                    source=VerifiedVia.CROSSREF,
                    query=CASES["ref-01"]["doi"],
                    found=True,
                    http_status=200,
                ),
            ),
        ),
        "ref-09": VerificationOutcome(
            status=ReferenceStatus.PROBLEM,
            verified_via=VerifiedVia.CROSSREF,
            metadata_match={"title": 1.0, "authors": 1.0, "journal": 1.0, "year_match": True},
            retraction_note="Ditarik oleh penerbit.",
            attempts=(
                Attempt(
                    source=VerifiedVia.CROSSREF,
                    query=CASES["ref-09"]["doi"],
                    found=True,
                    http_status=200,
                ),
            ),
        ),
        "ref-19": VerificationOutcome(
            status=ReferenceStatus.REVIEW,
            attempts=(
                Attempt(
                    source=VerifiedVia.CROSSREF,
                    query=CASES["ref-19"]["doi"],
                    found=False,
                    http_status=404,
                ),
                Attempt(
                    source=VerifiedVia.OPENALEX,
                    query=CASES["ref-19"]["doi"],
                    found=False,
                    http_status=200,
                ),
                Attempt(
                    source=VerifiedVia.DOAJ,
                    query=CASES["ref-19"]["doi"],
                    found=False,
                    http_status=200,
                ),
            ),
        ),
    }
    async with app.state.session_factory() as session:
        for case_id, outcome in outcomes.items():
            await save_outcome(
                session,
                project_id=dataset.project.id,
                run_id=dataset.run.id,
                reference=_query(case_id),
                outcome=outcome,
            )
        await session.commit()


@pytest.fixture
async def seeded(app: Any) -> AsyncIterator[Any]:
    await _seed(app)
    yield app


async def test_list_references_filters_status_and_search(seeded, client):
    dataset = seeded.state.dataset
    headers = auth_headers(seeded, dataset.owner)

    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references", headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert [item["status"] for item in body["items"]] == ["verified", "problem", "review"]

    filtered = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references?status=verified",
        headers=headers,
    )
    assert filtered.json()["total"] == 1

    searched = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references?q=subsidi",
        headers=headers,
    )
    assert searched.json()["total"] == 1

    paged = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references?limit=1&offset=1",
        headers=headers,
    )
    assert paged.json()["items"][0]["status"] == "problem"


async def test_attempts_are_ordered_and_scoped(seeded, client):
    dataset = seeded.state.dataset
    headers = auth_headers(seeded, dataset.owner)

    listing = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references?status=review", headers=headers
    )
    reference_id = listing.json()["items"][0]["id"]
    response = await client.get(f"/api/v1/references/{reference_id}/attempts", headers=headers)

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["source"] for item in items] == ["crossref", "openalex", "doaj"]
    assert [item["http_status"] for item in items] == [404, 200, 200]

    outsider = await client.get(
        f"/api/v1/references/{reference_id}/attempts",
        headers=auth_headers(seeded, dataset.outsider),
    )
    assert outsider.status_code == 403


async def test_summary_counts_three_status(seeded, client):
    dataset = seeded.state.dataset
    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references/summary",
        headers=auth_headers(seeded, dataset.owner),
    )
    assert response.status_code == 200
    assert response.json() == {"verified": 1, "review": 1, "problem": 1, "total": 3}


async def test_owner_can_read_and_unknown_project_is_404(seeded, client):
    dataset = seeded.state.dataset
    allowed = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references",
        headers=auth_headers(seeded, dataset.owner),
    )
    assert allowed.status_code == 200

    forbidden = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references",
        headers=auth_headers(seeded, dataset.outsider),
    )
    assert forbidden.status_code == 403

    unknown = await client.get(
        f"/api/v1/projects/{uuid.uuid4()}/references",
        headers=auth_headers(seeded, dataset.owner),
    )
    assert unknown.status_code == 404


async def test_project_list_includes_reference_summary(seeded, client):
    dataset = seeded.state.dataset
    response = await client.get(
        "/api/v1/projects",
        headers=auth_headers(seeded, dataset.owner),
    )
    assert response.status_code == 200
    item = next(row for row in response.json()["items"] if row["id"] == str(dataset.project.id))
    assert item["reference_summary"] == {
        "status": "problem",
        "label": "1 Ditarik oleh penerbit",
        "detail": "1 cocok · 1 perlu dicek · 1 ditarik",
        "icon": "retracted",
    }
    assert item["retracted_count"] == 1
    assert item["readiness_score"] == readiness_score(3, 5)


async def test_saving_same_reference_updates_row_and_appends_attempts(app):
    dataset = app.state.dataset
    first = VerificationOutcome(
        status=ReferenceStatus.REVIEW,
        attempts=(
            Attempt(
                source=VerifiedVia.CROSSREF,
                query=str(CASES["ref-19"]["doi"]),
                found=False,
                http_status=404,
            ),
        ),
    )
    second = VerificationOutcome(
        status=ReferenceStatus.VERIFIED,
        verified_via=VerifiedVia.DOAJ,
        metadata_match={"title": 1.0, "authors": 1.0, "journal": 1.0, "year_match": True},
        attempts=(
            Attempt(
                source=VerifiedVia.CROSSREF,
                query=str(CASES["ref-19"]["doi"]),
                found=False,
                http_status=404,
            ),
            Attempt(
                source=VerifiedVia.OPENALEX,
                query=str(CASES["ref-19"]["doi"]),
                found=False,
                http_status=200,
            ),
            Attempt(
                source=VerifiedVia.DOAJ,
                query=str(CASES["ref-19"]["doi"]),
                found=True,
                http_status=200,
            ),
        ),
    )
    async with app.state.session_factory() as session:
        await save_outcome(
            session,
            project_id=dataset.project.id,
            run_id=dataset.run.id,
            reference=_query("ref-19"),
            outcome=first,
        )
        row = await save_outcome(
            session,
            project_id=dataset.project.id,
            run_id=dataset.run.id,
            reference=_query("ref-19"),
            outcome=second,
        )
        await session.commit()
        rows = list(await session.scalars(sa.select(Reference)))
        attempts = list(await session.scalars(sa.select(VerificationAttempt)))

    assert len(rows) == 1
    assert row.status is ReferenceStatus.VERIFIED
    assert len(attempts) == 4


async def test_reference_list_exposes_metadata_match_for_identity_mismatch(app, client):
    dataset = app.state.dataset
    case = CASES["ref-10"]
    candidate = case["expected"]["candidate"]
    match = metadata_match(_query("ref-10"), candidate)
    outcome = VerificationOutcome(
        status=ReferenceStatus.REVIEW,
        metadata_match=match,
        attempts=(
            Attempt(
                source=VerifiedVia.CROSSREF,
                query=str(case["doi"]),
                found=True,
                http_status=200,
            ),
        ),
    )

    async with app.state.session_factory() as session:
        await save_outcome(
            session,
            project_id=dataset.project.id,
            run_id=dataset.run.id,
            reference=_query("ref-10"),
            outcome=outcome,
        )
        await session.commit()

    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}/references",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["status"] == "review"
    assert item["verified_via"] is None
    assert item["metadata_match"] == match
    assert item["metadata_match"]["title"] < 0.90
    assert item["metadata_match"]["year_match"] is False
