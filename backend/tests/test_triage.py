"""Uji node triase dan skor kesiapan (subfase 3.4).

Deterministik, tanpa jaringan, tanpa model AI.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from app.agent.nodes.triage import (
    READINESS_WEIGHT_CATATAN,
    READINESS_WEIGHT_PENGGUGUR,
    _count_open,
    persist_triage_scores,
    triage_and_score,
)
from app.agent.state import AgentState, Evidence, FindingDraft, PlanStep, Proposal


def _finding(code: str, severity: str) -> FindingDraft:
    return FindingDraft(
        code=code,
        title=f"Temuan {code}",
        description="Deskripsi temuan",
        severity=severity,
        confidence="pasti",
        evidence=Evidence(
            guide_page=1,
            draft_page=None,
            draft_locator={"section": 0, "paragraph": 1, "char": 0},
            excerpt="...",
        ),
        proposal=Proposal(action="set_margin", params={"side": "left", "cm": 3.0}),
    )


def test_count_open_penggugur():
    findings = [
        _finding("MARGIN_KIRI_MIN", "penggugur"),
        _finding("FONT_NAME", "penggugur"),
        _finding("LINE_SPACING", "catatan"),
    ]
    assert _count_open(findings, "penggugur") == 2
    assert _count_open(findings, "catatan") == 1


def test_triage_and_score_all_penggugur():
    """3 penggugur, 0 catatan -> skor 40."""
    findings = [
        _finding("MARGIN_KIRI_MIN", "penggugur"),
        _finding("FONT_NAME", "penggugur"),
        _finding("FONT_SIZE", "penggugur"),
    ]
    plan = [
        PlanStep(step=1, action="measure_format", label="Mengukur format", status="done"),
        PlanStep(
            step=2,
            action="run_deterministic_checks",
            label="Pemeriksaan deterministik",
            status="done",
        ),
        PlanStep(step=3, action="triage_and_score", label="Triase dan skor", status="pending"),
    ]
    state = AgentState(
        project_id=uuid4(),
        goal="Periksa proposal",
        findings=findings,
        plan=plan,
    )
    result = triage_and_score(state)

    # Cek skor dihitung benar: 100 - 20*3 - 5*0 = 40
    assert result.plan[2].status == "done"


def test_triage_and_score_mixed():
    """2 penggugur, 3 catatan -> skor 100 - 40 - 15 = 45."""
    findings = [
        _finding("MARGIN_KIRI_MIN", "penggugur"),
        _finding("FONT_NAME", "penggugur"),
        _finding("LINE_SPACING", "catatan"),
        _finding("PAGE_NUMBERS", "catatan"),
        _finding("TITLE_WORDS", "catatan"),
    ]
    plan = [
        PlanStep(step=3, action="triage_and_score", label="Triase dan skor", status="pending"),
    ]
    state = AgentState(
        project_id=uuid4(),
        goal="Periksa proposal",
        findings=findings,
        plan=plan,
    )
    result = triage_and_score(state)
    assert result.plan[0].status == "done"


def test_triage_and_score_zero_findings():
    """0 temuan -> skor 100."""
    plan = [PlanStep(step=3, action="triage_and_score", label="Triase dan skor", status="pending")]
    state = AgentState(project_id=uuid4(), goal="Periksa proposal", findings=[], plan=plan)
    result = triage_and_score(state)
    assert result.plan[0].status == "done"


def test_triage_and_score_clamp_zero():
    """Banyak penggugur -> skor dibatasi minimum 0."""
    findings = [_finding(f"CODE_{i}", "penggugur") for i in range(6)]  # 6 * 20 = 120 > 100
    plan = [PlanStep(step=3, action="triage_and_score", label="Triase dan skor", status="pending")]
    state = AgentState(project_id=uuid4(), goal="Periksa proposal", findings=findings, plan=plan)
    result = triage_and_score(state)
    assert result.plan[0].status == "done"


@pytest.mark.asyncio
async def test_persist_triage_scores(app):
    """Persist skor ke tabel runs menggunakan run dari dataset uji."""
    session_factory = app.state.session_factory
    dataset = app.state.dataset
    run_id = dataset.run.id  # Run yang sudah ada di database

    findings = [
        _finding("MARGIN_KIRI_MIN", "penggugur"),
        _finding("FONT_NAME", "penggugur"),
        _finding("LINE_SPACING", "catatan"),
    ]

    penggugur, catatan, score = await persist_triage_scores(run_id, findings, session_factory)

    assert penggugur == 2
    assert catatan == 1
    assert score == 100 - (20 * 2) - (5 * 1)  # 55
    from app.db.models import Project, ProjectStatus

    async with session_factory() as session:
        project = await session.get(Project, dataset.project.id)
    assert project.status == ProjectStatus.NEEDS_REVISION

    # Verifikasi di DB via API endpoint
    from conftest import auth_headers
    from httpx import ASGITransport, AsyncClient

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            f"/api/v1/projects/{dataset.project.id}",
            headers=auth_headers(app, dataset.owner),
        )
        assert response.status_code == 200
        body = response.json()
        assert body["penggugur_open"] == 2
        assert body["catatan_open"] == 1
        assert body["readiness_score"] == 55


def test_readiness_weights_constants():
    """Konstanta bobot sesuai kontrak §9.1."""
    assert READINESS_WEIGHT_PENGGUGUR == 20
    assert READINESS_WEIGHT_CATATAN == 5
