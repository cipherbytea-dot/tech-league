"""Uji daftar pustaka aturan aktif ``GET /rulesets``."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from conftest import auth_headers
from httpx import AsyncClient

from app.db.models import (
    CheckMethod,
    ExtractionStrategy,
    Rule,
    Ruleset,
    RulesetStatus,
    Severity,
)


def _ruleset(
    *,
    scheme_code: str,
    institution: str = "Universitas Contoh",
    year: int = 2027,
    status: RulesetStatus = RulesetStatus.ACTIVE,
    rule_count: int = 2,
) -> tuple[Ruleset, list[Rule]]:
    ruleset = Ruleset(
        id=uuid.uuid4(),
        scheme_code=scheme_code,
        institution=institution,
        year=year,
        version=1,
        name=f"Pustaka {scheme_code}",
        status=status,
        extraction_strategy=ExtractionStrategy.STRUCTURED,
    )
    rules = [
        Rule(
            ruleset_id=ruleset.id,
            code=f"RULE_{index}",
            title=f"Aturan {index}",
            category="format",
            requirement=f"Aturan contoh {index}.",
            check_method=CheckMethod.PASTI,
            severity=Severity.PENGGUGUR,
            guide_page=1,
            params={},
        )
        for index in range(rule_count)
    ]
    return ruleset, rules


@pytest.mark.asyncio
async def test_ruleset_list_hides_draft_and_counts_rules(
    app: Any,
    client: AsyncClient,
) -> None:
    active, active_rules = _ruleset(scheme_code="HIBAT-2027", rule_count=3)
    draft, draft_rules = _ruleset(
        scheme_code="HIBAT-DRAFT",
        status=RulesetStatus.DRAFT,
        rule_count=1,
    )
    async with app.state.session_factory() as session:
        session.add_all([active, draft])
        await session.flush()
        session.add_all([*active_rules, *draft_rules])
        await session.commit()

    response = await client.get(
        "/api/v1/rulesets",
        headers=auth_headers(app, app.state.dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["scheme_code"] == "HIBAT-2027"
    assert body["items"][0]["rule_count"] == 3
    assert "extraction_strategy" not in body["items"][0]


@pytest.mark.asyncio
async def test_ruleset_list_filters_and_paginates(app: Any, client: AsyncClient) -> None:
    first, first_rules = _ruleset(scheme_code="A-2027", institution="Universitas Satu")
    second, second_rules = _ruleset(
        scheme_code="B-2026",
        institution="Universitas Dua",
        year=2026,
    )
    third, third_rules = _ruleset(
        scheme_code="C-2025",
        institution="Universitas Tiga",
        year=2025,
    )
    async with app.state.session_factory() as session:
        session.add_all([first, second, third])
        await session.flush()
        session.add_all([*first_rules, *second_rules, *third_rules])
        await session.commit()

    headers = auth_headers(app, app.state.dataset.reviewer)
    filtered = await client.get(
        "/api/v1/rulesets",
        params={"scheme_code": "B-2026", "year": 2026},
        headers=headers,
    )
    page = await client.get(
        "/api/v1/rulesets",
        params={"limit": 1, "offset": 1},
        headers=headers,
    )

    assert filtered.status_code == 200
    assert [item["scheme_code"] for item in filtered.json()["items"]] == ["B-2026"]
    assert page.status_code == 200
    assert page.json()["total"] == 3
    assert len(page.json()["items"]) == 1
    assert page.json()["limit"] == 1
    assert page.json()["offset"] == 1


@pytest.mark.asyncio
async def test_ruleset_list_requires_authentication(client: AsyncClient) -> None:
    response = await client.get("/api/v1/rulesets")

    assert response.status_code == 401
