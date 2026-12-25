"""Uji node triase dan skor kesiapan (subfase 3.4).

Deterministik, tanpa jaringan, tanpa model AI.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
import sqlalchemy as sa

from app.agent.graph import AgentGraphState
from app.agent.nodes.triage import (
    READINESS_WEIGHT_CATATAN,
    READINESS_WEIGHT_PENGGUGUR,
    _count_open,
    persist_triage_scores,
    triage_run,
)
from app.agent.state import AgentState, Evidence, FindingDraft, Proposal
from app.db.models import Finding, FindingStatus, Run, RunEvent, RunStatus, Severity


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


def test_state_agen_dan_graf_memuat_goal():
    """AgentState sumber kebenaran; AgentGraphState memuat subset termasuk goal."""
    assert "goal" in AgentState.__dataclass_fields__
    assert {"run_id", "project_id", "goal", "plan", "status"} <= set(
        AgentGraphState.__annotations__
    )


async def _seed_triage_run(app: Any, findings: list[tuple[str, str]]) -> uuid.UUID:
    run_id = app.state.dataset.run.id
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        run.plan = [
            {
                "step": 1,
                "action": "check_compliance",
                "label": "Periksa kepatuhan",
                "status": "done",
            },
            {
                "step": 2,
                "action": "final_approval",
                "label": "Persetujuan Final",
                "status": "pending",
            },
        ]
        for code, severity in findings:
            session.add(
                Finding(
                    id=uuid.uuid4(),
                    run_id=run_id,
                    code=code,
                    title=f"Temuan {code}",
                    description="Deskripsi temuan sintetis.",
                    severity=Severity(severity),
                    confidence="pasti",
                    evidence={"guide_page": 1, "draft_page": None, "excerpt": "..."},
                    status=FindingStatus.OPEN,
                    proposal=None,
                    created_at=datetime.now(UTC),
                    updated_at=datetime.now(UTC),
                )
            )
        await session.commit()
    return run_id


async def _assert_triage_result(
    app: Any,
    *,
    findings: list[tuple[str, str]],
    expected_penggugur: int,
    expected_catatan: int,
    expected_score: int,
) -> None:
    run_id = await _seed_triage_run(app, findings)
    total, penggugur, catatan, score = await triage_run(app.state.session_factory, run_id)

    assert total == len(findings)
    assert penggugur == expected_penggugur
    assert catatan == expected_catatan
    assert score == expected_score
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        assert run.status == RunStatus.RUNNING
        assert run.penggugur_open == expected_penggugur
        assert run.catatan_open == expected_catatan
        assert run.readiness_score == expected_score
        assert run.plan is not None
        assert run.plan[0]["status"] == "done"
        assert run.plan[1]["status"] == "pending"
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )
    event_types = {event.type.value for event in events}
    assert "status" in event_types
    assert "gate" not in event_types
    triage_status = [
        event
        for event in events
        if event.type.value == "status"
        and event.message == "Pemeriksaan selesai; menyusun usulan perbaikan."
    ]
    assert len(triage_status) == 1
    assert triage_status[0].payload["status"] == "running"


@pytest.mark.asyncio
async def test_triage_run_tiga_penggugur_skor_40(app: Any):
    """3 penggugur, 0 catatan -> skor 40."""
    await _assert_triage_result(
        app,
        findings=[
            ("MARGIN_KIRI_MIN", "penggugur"),
            ("FONT_NAME", "penggugur"),
            ("FONT_SIZE", "penggugur"),
        ],
        expected_penggugur=3,
        expected_catatan=0,
        expected_score=40,
    )


@pytest.mark.asyncio
async def test_triage_run_campuran_skor_45(app: Any):
    """2 penggugur, 3 catatan -> skor 100 - 40 - 15 = 45."""
    await _assert_triage_result(
        app,
        findings=[
            ("MARGIN_KIRI_MIN", "penggugur"),
            ("FONT_NAME", "penggugur"),
            ("LINE_SPACING", "catatan"),
            ("PAGE_NUMBERS", "catatan"),
            ("TITLE_WORDS", "catatan"),
        ],
        expected_penggugur=2,
        expected_catatan=3,
        expected_score=45,
    )


@pytest.mark.asyncio
async def test_triage_run_tanpa_temuan_skor_100(app: Any):
    """0 temuan -> skor 100."""
    await _assert_triage_result(
        app,
        findings=[],
        expected_penggugur=0,
        expected_catatan=0,
        expected_score=100,
    )


@pytest.mark.asyncio
async def test_triage_run_banyak_penggugur_skor_dibatasi_nol(app: Any):
    """6 penggugur -> 6 * 20 = 120 > 100, skor dibatasi minimum 0."""
    await _assert_triage_result(
        app,
        findings=[(f"CODE_{index}", "penggugur") for index in range(6)],
        expected_penggugur=6,
        expected_catatan=0,
        expected_score=0,
    )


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


@pytest.mark.asyncio
async def test_persist_triage_scores_pendidikan_mengecualikan_temuan_sitasi(app: Any):
    """Pendidikan: temuan sitasi tidak mengurangi skor kesiapan."""
    findings = [
        _finding("MARGIN_KIRI_MIN", "penggugur"),
        _finding("SITASI_TANPA_RUJUKAN", "penggugur"),
        _finding("RUJUKAN_TIDAK_DIKUTIP", "catatan"),
    ]
    run_id = app.state.dataset.run.id

    penggugur, catatan, score = await persist_triage_scores(
        run_id,
        findings,
        app.state.session_factory,
        proposal_type="pendidikan",
    )

    assert (penggugur, catatan, score) == (1, 0, 80)


@pytest.mark.asyncio
async def test_persist_triage_scores_penelitian_tetap_menghitung_temuan_sitasi(app: Any):
    """Jenis lain tetap menghitung temuan sitasi seperti kontrak semula."""
    findings = [
        _finding("MARGIN_KIRI_MIN", "penggugur"),
        _finding("SITASI_TANPA_RUJUKAN", "penggugur"),
        _finding("RUJUKAN_TIDAK_DIKUTIP", "catatan"),
    ]

    penggugur, catatan, score = await persist_triage_scores(
        app.state.dataset.run.id,
        findings,
        app.state.session_factory,
        proposal_type="penelitian",
    )

    assert (penggugur, catatan, score) == (2, 1, 55)


@pytest.mark.asyncio
async def test_triage_run_pendidikan_mengecualikan_temuan_sitasi(app: Any):
    """``triage_run`` membaca jenis proyek dan mengecualikan temuan sitasi."""
    from app.db.models import Project, ProposalType

    async with app.state.session_factory() as session:
        project = await session.get(Project, app.state.dataset.project.id)
        assert project is not None
        project.proposal_type = ProposalType.PENDIDIKAN
        await session.commit()
    run_id = await _seed_triage_run(
        app,
        [("MARGIN_KIRI_MIN", "penggugur"), ("SITASI_TANPA_RUJUKAN", "penggugur")],
    )

    total, penggugur, catatan, score = await triage_run(app.state.session_factory, run_id)

    assert (total, penggugur, catatan, score) == (2, 1, 0, 80)
