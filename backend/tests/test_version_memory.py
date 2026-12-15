"""Uji memori antarversi (subfase 4.4).

Deterministik, tanpa jaringan, tanpa model AI. Seluruh data sintetis.
Membuktikan unggah v1→v3 menurunkan jumlah temuan dan pencatatannya.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import auth_headers
from httpx import AsyncClient

from app.agent.nodes.triage import persist_triage_scores
from app.agent.state import Evidence, FindingDraft
from app.db.models import (
    Finding,
    FindingStatus,
    Project,
    ProjectStatus,
    Run,
    RunStatus,
    Severity,
    User,
)
from app.services.version_memory import (
    build_timeline,
    finding_codes,
    mark_fixed_findings,
    previous_run,
)

BASE_TIME = datetime(2026, 12, 10, 8, 0, tzinfo=UTC)


def _project(owner: User, *, key: str = "memori") -> Project:
    now = datetime.now(UTC)
    return Project(
        id=uuid.uuid4(),
        owner_id=owner.id,
        title=f"Proyek {key}",
        scheme_code="PDP-2026",
        scheme_name="Penelitian Dosen Pemula 2026",
        institution="Universitas Contoh",
        deadline_at=now + timedelta(days=10),
        status=ProjectStatus.NEEDS_REVISION,
        goal="Periksa proposal.",
        created_at=now,
        updated_at=now,
    )


def _run(
    project: Project,
    owner: User,
    *,
    when: datetime,
    penggugur: int = 0,
    catatan: int = 0,
    status: RunStatus = RunStatus.COMPLETED,
) -> Run:
    return Run(
        id=uuid.uuid4(),
        project_id=project.id,
        goal="Periksa proposal.",
        status=status,
        plan=[],
        penggugur_open=penggugur,
        catatan_open=catatan,
        readiness_score=max(0, 100 - 20 * penggugur - 5 * catatan),
        created_by=owner.id,
        started_at=when,
        finished_at=when,
        created_at=when,
    )


def _finding(
    run_id: uuid.UUID,
    code: str,
    severity: Severity = Severity.PENGGUGUR,
) -> Finding:
    return Finding(
        id=uuid.uuid4(),
        run_id=run_id,
        code=code,
        title=f"Temuan {code}",
        description="Deskripsi temuan sintetis.",
        severity=severity,
        confidence="pasti",
        evidence={"guide_page": 1, "draft_page": None, "excerpt": "..."},
        status=FindingStatus.OPEN,
        proposal=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


def _draft(code: str, severity: str = "penggugur") -> FindingDraft:
    return FindingDraft(
        code=code,
        title=f"Temuan {code}",
        description="Deskripsi temuan.",
        severity=severity,
        confidence="pasti",
        evidence=Evidence(
            guide_page=1,
            draft_page=None,
            draft_locator={"section": 0, "paragraph": 1, "char": 0},
            excerpt="...",
        ),
        proposal=None,
    )


@pytest.mark.asyncio
async def test_mark_fixed_marks_only_absent_codes(app: Any) -> None:
    """Kode yang hilang di run baru ditandai ``fixed``; yang muncul tetap."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner)
        session.add(project)
        first = _run(project, owner, when=BASE_TIME)
        second = _run(project, owner, when=BASE_TIME + timedelta(hours=1))
        session.add_all([first, second])
        await session.flush()
        session.add_all(
            [
                _finding(first.id, "MARGIN_KIRI"),
                _finding(first.id, "SPASI_BARIS"),
                _finding(first.id, "SITASI_TANPA_RUJUKAN"),
            ]
        )
        await session.flush()

        marked = await mark_fixed_findings(session, second.id, {"MARGIN_KIRI", "SPASI_BARIS"})
        await session.commit()

        assert marked == ["SITASI_TANPA_RUJUKAN"]
        rows = {
            row.code: row.status
            for row in await session.scalars(sa.select(Finding).where(Finding.run_id == first.id))
        }
        assert rows["MARGIN_KIRI"] == FindingStatus.OPEN
        assert rows["SPASI_BARIS"] == FindingStatus.OPEN
        assert rows["SITASI_TANPA_RUJUKAN"] == FindingStatus.FIXED


@pytest.mark.asyncio
async def test_mark_fixed_without_previous_run_is_empty(app: Any) -> None:
    """Run pertama tidak punya pembanding; tidak ada yang ditandai."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="solo")
        session.add(project)
        run = _run(project, owner, when=BASE_TIME)
        session.add(run)
        await session.flush()
        session.add(_finding(run.id, "MARGIN_KIRI"))
        await session.flush()

        assert await mark_fixed_findings(session, run.id, set()) == []
        await session.commit()


@pytest.mark.asyncio
async def test_mark_fixed_is_idempotent(app: Any) -> None:
    """Pemanggilan ulang tidak menggandakan penandaan."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="idem")
        session.add(project)
        first = _run(project, owner, when=BASE_TIME)
        second = _run(project, owner, when=BASE_TIME + timedelta(hours=1))
        session.add_all([first, second])
        await session.flush()
        session.add(_finding(first.id, "FONT_NAME"))
        await session.flush()

        assert await mark_fixed_findings(session, second.id, set()) == ["FONT_NAME"]
        assert await mark_fixed_findings(session, second.id, set()) == []
        await session.commit()


@pytest.mark.asyncio
async def test_previous_run_orders_by_created_at(app: Any) -> None:
    """Run pembanding adalah run tepat sebelumnya menurut waktu."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="prev")
        session.add(project)
        first = _run(project, owner, when=BASE_TIME)
        second = _run(project, owner, when=BASE_TIME + timedelta(hours=1))
        third = _run(project, owner, when=BASE_TIME + timedelta(hours=2))
        session.add_all([first, second, third])
        await session.flush()

        assert (await previous_run(session, third)).id == second.id
        assert (await previous_run(session, second)).id == first.id
        assert await previous_run(session, first) is None


@pytest.mark.asyncio
async def test_timeline_records_findings_decreasing_v1_to_v3(app: Any) -> None:
    """v1→v3: jumlah temuan menurun dan kode yang hilang tercatat."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="timeline")
        session.add(project)
        v1 = _run(project, owner, when=BASE_TIME, penggugur=3, catatan=2)
        v2 = _run(project, owner, when=BASE_TIME + timedelta(hours=1), penggugur=2, catatan=1)
        v3 = _run(project, owner, when=BASE_TIME + timedelta(hours=2), penggugur=1, catatan=0)
        session.add_all([v1, v2, v3])
        await session.flush()
        session.add_all(
            [_finding(v1.id, code) for code in ("A", "B", "C", "D", "E")]
            + [_finding(v2.id, code) for code in ("A", "B", "C")]
            + [_finding(v3.id, "A")]
        )
        await session.flush()

        items, total = await build_timeline(session, project.id)

        assert total == 3
        # Terbaru lebih dulu.
        assert [item["id"] for item in items] == [str(v3.id), str(v2.id), str(v1.id)]
        counts = [len(item["finding_codes"]) for item in items]
        assert counts == [1, 3, 5]
        assert items[0]["fixed_codes"] == ["B", "C"]
        assert items[1]["fixed_codes"] == ["D", "E"]
        assert items[2]["fixed_codes"] == []
        assert items[0]["penggugur_open"] == 1
        assert items[2]["catatan_open"] == 2
        assert items[0]["revision_id"] is None


@pytest.mark.asyncio
async def test_persist_triage_scores_marks_previous_findings_fixed(app: Any) -> None:
    """Skor triase 3.4 menyimpan skor sekaligus merekam temuan yang hilang."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="triage")
        session.add(project)
        v1 = _run(project, owner, when=BASE_TIME, penggugur=2, catatan=1)
        v2 = _run(project, owner, when=BASE_TIME + timedelta(hours=1))
        session.add_all([v1, v2])
        await session.flush()
        session.add_all(
            [
                _finding(v1.id, "MARGIN_KIRI"),
                _finding(v1.id, "FONT_NAME"),
                _finding(v1.id, "SPASI_BARIS", Severity.CATATAN),
                _finding(v2.id, "MARGIN_KIRI"),
                _finding(v2.id, "FONT_NAME"),
            ]
        )
        await session.commit()
        project_id, v1_id, v2_id = project.id, v1.id, v2.id

    penggugur, catatan, score = await persist_triage_scores(
        v2_id,
        [_draft("MARGIN_KIRI"), _draft("FONT_NAME")],
        app.state.session_factory,
    )

    assert (penggugur, catatan, score) == (2, 0, 60)

    async with app.state.session_factory() as session:
        v1_rows = {
            row.code: row.status
            for row in await session.scalars(sa.select(Finding).where(Finding.run_id == v1_id))
        }
        assert v1_rows["SPASI_BARIS"] == FindingStatus.FIXED
        assert v1_rows["MARGIN_KIRI"] == FindingStatus.OPEN
        assert v1_rows["FONT_NAME"] == FindingStatus.OPEN

        items, _total = await build_timeline(session, project_id)
        assert items[0]["fixed_codes"] == ["SPASI_BARIS"]
        assert items[0]["readiness_score"] == 60


@pytest.mark.asyncio
async def test_finding_codes_returns_set(app: Any) -> None:
    """Kode temuan satu run dikumpulkan tanpa duplikat."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="codes")
        session.add(project)
        run = _run(project, owner, when=BASE_TIME)
        session.add(run)
        await session.flush()
        session.add_all([_finding(run.id, "A"), _finding(run.id, "A"), _finding(run.id, "B")])
        await session.flush()
        assert await finding_codes(session, run.id) == {"A", "B"}


@pytest.mark.asyncio
async def test_project_runs_endpoint_returns_timeline(app: Any, client: AsyncClient) -> None:
    """``GET /projects/{id}/runs`` mengembalikan linimasa sesuai kontrak §5.11."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="endpoint")
        session.add(project)
        v1 = _run(project, owner, when=BASE_TIME, penggugur=2, catatan=0)
        v2 = _run(project, owner, when=BASE_TIME + timedelta(hours=1), penggugur=1, catatan=0)
        session.add_all([v1, v2])
        await session.flush()
        session.add_all(
            [
                _finding(v1.id, "MARGIN_KIRI"),
                _finding(v1.id, "FONT_NAME"),
                _finding(v2.id, "MARGIN_KIRI"),
            ]
        )
        await session.commit()
        project_id = project.id

    response = await client.get(
        f"/api/v1/projects/{project_id}/runs",
        headers=auth_headers(app, owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["limit"] == 20
    assert body["offset"] == 0
    latest = body["items"][0]
    assert latest["penggugur_open"] == 1
    assert latest["finding_codes"] == ["MARGIN_KIRI"]
    assert latest["fixed_codes"] == ["FONT_NAME"]
    assert "revision_id" in latest
    assert "readiness_score" in latest
    assert "created_at" in latest


@pytest.mark.asyncio
async def test_project_runs_endpoint_rejects_outsider(app: Any, client: AsyncClient) -> None:
    """Pengguna lain tidak boleh membaca linimasa proyek."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="asing")
        session.add(project)
        await session.commit()
        project_id = project.id

    response = await client.get(
        f"/api/v1/projects/{project_id}/runs",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_project_runs_endpoint_paginates(app: Any, client: AsyncClient) -> None:
    """Paginasi menjaga urutan terbaru lebih dulu."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="halaman")
        session.add(project)
        runs = [_run(project, owner, when=BASE_TIME + timedelta(hours=index)) for index in range(3)]
        session.add_all(runs)
        await session.commit()
        project_id = project.id
        newest_id = str(runs[-1].id)

    response = await client.get(
        f"/api/v1/projects/{project_id}/runs?limit=1&offset=0",
        headers=auth_headers(app, owner),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 1
    assert body["items"][0]["id"] == newest_id
