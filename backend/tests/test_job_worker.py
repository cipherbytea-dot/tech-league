"""Uji integrasi worker antrean: queued sampai status terminal."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import FIXTURES

from app.agent.graph import build_agent_graph, graph_config
from app.db.models import (
    Approval,
    Artifact,
    AuditLog,
    CheckMethod,
    Document,
    DocumentKind,
    ExtractionStrategy,
    Finding,
    Project,
    ProjectStatus,
    ProposalType,
    Reference,
    Revision,
    Rule,
    Ruleset,
    RulesetStatus,
    Run,
    RunEvent,
    RunStatus,
    Severity,
)
from app.main import _psycopg_url
from app.services.job_worker import (
    _close_completed_plan,
    process_next_queued_run,
    process_run,
)

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
GUIDE_RULES = MANIFEST["guide"]["rule_table"]["rules"]
DRAFT_PATH = FIXTURES / "drafts" / "proposal_fiktif_v1.docx"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PROJECT_NAME = "Proposal Uji Worker"
INSTITUTION = "Universitas Uji Worker"
SCHEME_CODE = "UJI-2027"
DEADLINE = datetime(2027, 6, 30, 16, 59, tzinfo=UTC)


class EmptyMetadataClient:
    """Klien metadata palsu yang selalu tidak menemukan kandidat."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def query(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {
            "found": False,
            "candidates": [],
            "meta": {"http_status": 200, "latency_ms": 1},
        }

    async def aclose(self) -> None:
        return None


async def _ruleset(session: Any) -> Ruleset:
    ruleset = Ruleset(
        id=uuid.uuid4(),
        scheme_code=SCHEME_CODE,
        institution=INSTITUTION,
        proposal_type=ProposalType.PENELITIAN,
        year=DEADLINE.year,
        version=1,
        name="Skema Uji Worker",
        deadline_at=DEADLINE,
        status=RulesetStatus.ACTIVE,
        extraction_strategy=ExtractionStrategy.STRUCTURED,
        warnings=[],
    )
    session.add(ruleset)
    await session.flush()
    for item in GUIDE_RULES:
        session.add(
            Rule(
                ruleset_id=ruleset.id,
                code=item["code"],
                title=item["title"],
                category=item["category"],
                requirement=item["requirement"],
                check_method=CheckMethod(item["check_method"]),
                severity=Severity(item["severity"]),
                guide_page=item["guide_page"],
                params=dict(item["params"]),
            )
        )
    return ruleset


def _project(
    session: Any,
    owner_id: uuid.UUID,
    *,
    consent: bool = True,
) -> Project:
    now = datetime.now(UTC)
    project = Project(
        id=uuid.uuid4(),
        owner_id=owner_id,
        title=PROJECT_NAME,
        scheme_code=SCHEME_CODE,
        scheme_name="Skema Uji Worker 2027",
        institution=INSTITUTION,
        proposal_type=ProposalType.PENELITIAN,
        deadline_at=DEADLINE,
        status=ProjectStatus.CHECKING,
        goal="Periksa proposal uji worker.",
        data_consent_at=now if consent else None,
        retention_expires_at=now + timedelta(days=7),
        created_at=now,
        updated_at=now,
    )
    session.add(project)
    return project


def _draft(
    session: Any,
    project: Project,
    owner_id: uuid.UUID,
    storage_root: Path,
    *,
    write_file: bool = True,
) -> Document:
    data = DRAFT_PATH.read_bytes()
    storage_key = f"projects/{project.id}/draft/proposal_v1.docx"
    document = Document(
        id=uuid.uuid4(),
        project_id=project.id,
        kind=DocumentKind.DRAFT,
        version_label="v1",
        original_filename="proposal_v1.docx",
        mime_type=DOCX_MIME,
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        storage_key=storage_key,
        uploaded_by=owner_id,
        created_at=datetime.now(UTC),
    )
    session.add(document)
    if write_file:
        target = storage_root / storage_key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return document


async def _queued_run(
    application: Any,
    *,
    consent: bool = True,
    ruleset_id: Any = "valid",
    draft_file: bool = True,
    attach_draft: bool = True,
) -> tuple[Project, Run]:
    session_factory = application.state.session_factory
    storage_root = Path(application.state.settings.storage_root)
    owner = application.state.dataset.owner
    async with session_factory() as session:
        project = _project(session, owner.id, consent=consent)
        await session.flush()
        ruleset = await _ruleset(session) if ruleset_id == "valid" else None
        if ruleset is not None:
            await session.flush()
        document = _draft(
            session,
            project,
            owner.id,
            storage_root,
            write_file=draft_file,
        )
        await session.flush()
        resolved_ruleset = (
            ruleset.id
            if ruleset is not None
            else (uuid.uuid4() if ruleset_id is None else ruleset_id)
        )
        run = Run(
            id=uuid.uuid4(),
            project_id=project.id,
            ruleset_id=resolved_ruleset,
            base_document_id=document.id if attach_draft else None,
            goal="Periksa proposal uji worker.",
            status=RunStatus.QUEUED,
            created_by=owner.id,
            created_at=datetime.now(UTC),
        )
        session.add(run)
        await session.commit()
        return project, run


async def _process(application: Any, run_id: uuid.UUID) -> RunStatus | None:
    graph = build_agent_graph(
        application.state.session_factory,
        storage_root=application.state.settings.storage_root or None,
        settings=application.state.settings,
    )
    return await process_run(
        application.state.session_factory,
        run_id,
        graph=graph,
        broker=application.state.broker,
        storage_root=application.state.settings.storage_root or None,
        crossref=EmptyMetadataClient(),
        openalex=EmptyMetadataClient(),
        doaj=EmptyMetadataClient(),
        settings=application.state.settings,
    )


async def test_process_run_reaches_completed_with_auto_approval(
    app: Any,
) -> None:
    project, run = await _queued_run(app)
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        settings=app.state.settings,
    )
    crossref = EmptyMetadataClient()
    openalex = EmptyMetadataClient()
    doaj = EmptyMetadataClient()

    status = await process_run(
        app.state.session_factory,
        run.id,
        graph=graph,
        broker=app.state.broker,
        storage_root=app.state.settings.storage_root or None,
        crossref=crossref,
        openalex=openalex,
        doaj=doaj,
        settings=app.state.settings,
    )

    assert status == RunStatus.COMPLETED
    async with app.state.session_factory() as session:
        refreshed = await session.get(Run, run.id)
        assert refreshed is not None
        assert refreshed.status == RunStatus.COMPLETED
        assert refreshed.finished_at is not None
        assert refreshed.readiness_score is not None
        steps = {step["action"]: step["status"] for step in refreshed.plan}
        assert len(steps) == 15
        assert steps["read_document"] == "done"
        assert steps["measure_format"] == "done"
        assert steps["build_checklist"] == "done"
        assert steps["check_compliance"] == "done"
        assert steps["crosscheck_citations"] == "done"
        assert steps["check_numbers"] == "done"
        assert steps["query_crossref"] == "done"
        assert steps["query_openalex"] == "done"
        assert steps["query_doaj"] == "done"
        assert steps["triage_and_score"] == "done"
        assert steps["find_replacement"] == "skipped"
        assert steps["build_proposals"] == "done"
        assert steps["final_approval"] == "done"
        assert steps["write_revision"] == "done"
        assert steps["send_package"] == "done"

        stored_project = await session.get(Project, project.id)
        assert stored_project is not None
        assert stored_project.status == ProjectStatus.SUBMITTED

        findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == run.id)))
        codes = {finding.code for finding in findings}
        assert {
            "BUDGET_OVER_CEILING",
            "BUDGET_ITEM_MISMATCH",
            "MEMBER_COUNT_OUT_OF_RANGE",
            "MIN_REFERENCES",
            "SITASI_TANPA_RUJUKAN",
        } <= codes
        for finding in findings:
            assert finding.severity.value in {"penggugur", "catatan"}
            assert finding.confidence.value in {"pasti", "perkiraan", "model"}
            assert finding.evidence.get("draft_locator") is not None
            assert finding.status.value == "accepted"

        references = list(
            await session.scalars(sa.select(Reference).where(Reference.project_id == project.id))
        )
        assert len(references) == 12
        assert all(reference.status.value == "review" for reference in references)

        approvals = list(
            await session.scalars(sa.select(Approval).where(Approval.run_id == run.id))
        )
        assert len(approvals) == len(findings)
        assert {item.decision.value for item in approvals} == {"accept"}
        assert all(item.note == "Diputuskan otomatis oleh sistem." for item in approvals)
        revisions = int(
            await session.scalar(
                sa.select(sa.func.count()).select_from(Revision).where(Revision.run_id == run.id)
            )
            or 0
        )
        assert revisions == 1
        artifacts = int(
            await session.scalar(
                sa.select(sa.func.count()).select_from(Artifact).where(Artifact.run_id == run.id)
            )
            or 0
        )
        assert artifacts >= 1

        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run.id).order_by(RunEvent.seq)
            )
        )
        types = [event.type for event in events]
        assert "plan" in types
        assert types.count("tool_call") >= 6
        assert "finding" in types
        assert "gate" not in types
        assert not any(
            event.type == "status" and event.payload.get("status") == "awaiting_approval"
            for event in events
        )
        auto_result = next(
            event
            for event in events
            if event.type == "tool_result" and event.tool_name == "final_approval"
        )
        assert auto_result.payload.get("auto") is True
        running_messages = [
            event.message
            for event in events
            if event.type == "status" and event.payload.get("status") == "running"
        ]
        assert "Pemeriksaan selesai; menyusun usulan perbaikan." in running_messages

    assert crossref.calls
    assert openalex.calls
    assert doaj.calls
    snapshot = await graph.aget_state(graph_config(run.id))
    assert not tuple(snapshot.next)


async def test_process_run_is_idempotent_for_non_queued_run(app: Any) -> None:
    _project_row, run = await _queued_run(app)
    assert await _process(app, run.id) == RunStatus.COMPLETED
    assert await _process(app, run.id) == RunStatus.COMPLETED
    async with app.state.session_factory() as session:
        findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == run.id)))
        events = list(await session.scalars(sa.select(RunEvent).where(RunEvent.run_id == run.id)))
        stored = await session.get(Run, run.id)
        assert len(findings) == len({finding.code for finding in findings})
        assert stored is not None
        assert (
            len(
                [
                    event
                    for event in events
                    if event.type == "status" and event.payload.get("status") == "completed"
                ]
            )
            == 1
        )
        assert (
            len(
                [
                    event
                    for event in events
                    if event.type == "plan" and event.payload.get("plan") == stored.plan
                ]
            )
            == 1
        )


async def test_process_next_queued_run_processes_oldest_queued(app: Any) -> None:
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        settings=app.state.settings,
    )
    assert (
        await process_next_queued_run(
            app.state.session_factory,
            graph=graph,
            crossref=EmptyMetadataClient(),
            openalex=EmptyMetadataClient(),
            doaj=EmptyMetadataClient(),
            settings=app.state.settings,
            storage_root=app.state.settings.storage_root or None,
        )
        is None
    )
    _project, run = await _queued_run(app)
    processed = await process_next_queued_run(
        app.state.session_factory,
        graph=graph,
        broker=app.state.broker,
        crossref=EmptyMetadataClient(),
        openalex=EmptyMetadataClient(),
        doaj=EmptyMetadataClient(),
        settings=app.state.settings,
        storage_root=app.state.settings.storage_root or None,
    )
    assert processed == run.id
    async with app.state.session_factory() as session:
        refreshed = await session.get(Run, run.id)
        assert refreshed is not None
        assert refreshed.status == RunStatus.COMPLETED


async def test_close_completed_plan_menutup_langkah_generik_dan_idempoten(app: Any) -> None:
    _project, run = await _queued_run(app)
    async with app.state.session_factory() as session:
        stored = await session.get(Run, run.id)
        assert stored is not None
        stored.status = RunStatus.COMPLETED
        stored.plan = [
            {"step": 1, "action": "read_document", "label": "Baca", "status": "done"},
            {"step": 2, "action": "write_revision", "label": "Revisi", "status": "running"},
            {"step": 3, "action": "send_package", "label": "Kirim", "status": "pending"},
            {"step": 4, "action": "crosscheck_citations", "label": "Sitasi", "status": "skipped"},
        ]
        await session.commit()
    await _close_completed_plan(app.state.session_factory, app.state.broker, run.id)
    await _close_completed_plan(app.state.session_factory, app.state.broker, run.id)
    async with app.state.session_factory() as session:
        stored = await session.get(Run, run.id)
        assert stored is not None
        plan = {step["action"]: step["status"] for step in stored.plan}
        events = list(
            await session.scalars(
                sa.select(RunEvent)
                .where(RunEvent.run_id == run.id, RunEvent.type == "plan")
                .order_by(RunEvent.seq)
            )
        )
    assert plan == {
        "read_document": "done",
        "write_revision": "done",
        "send_package": "done",
        "crosscheck_citations": "skipped",
    }
    assert len(events) == 1
    assert events[0].payload["plan"] == stored.plan


async def test_close_completed_plan_tidak_menutup_run_gagal(app: Any) -> None:
    _project, run = await _queued_run(app)
    async with app.state.session_factory() as session:
        stored = await session.get(Run, run.id)
        assert stored is not None
        stored.status = RunStatus.FAILED
        stored.plan = [{"step": 1, "action": "read_document", "label": "Baca", "status": "running"}]
        await session.commit()
    await _close_completed_plan(app.state.session_factory, app.state.broker, run.id)
    async with app.state.session_factory() as session:
        stored = await session.get(Run, run.id)
        assert stored is not None
        assert stored.plan is not None
        assert stored.plan[0]["status"] == "running"


async def test_close_completed_plan_tidak_menutup_run_dibatalkan(app: Any) -> None:
    _project, run = await _queued_run(app)
    async with app.state.session_factory() as session:
        stored = await session.get(Run, run.id)
        assert stored is not None
        stored.status = RunStatus.CANCELLED
        stored.plan = [{"step": 1, "action": "read_document", "label": "Baca", "status": "running"}]
        await session.commit()
    await _close_completed_plan(app.state.session_factory, app.state.broker, run.id)
    async with app.state.session_factory() as session:
        stored = await session.get(Run, run.id)
        assert stored is not None
        assert stored.plan is not None
        assert stored.plan[0]["status"] == "running"


async def test_process_run_menandai_failed_bila_graf_gagal_sebelum_terminal(app: Any) -> None:
    _project, run = await _queued_run(app)

    class BrokenGraph:
        async def ainvoke(self, *_args: Any, **_kwargs: Any) -> dict[str, Any]:
            raise RuntimeError("graf gagal")

    status = await process_run(
        app.state.session_factory,
        run.id,
        graph=BrokenGraph(),
        broker=app.state.broker,
        storage_root=app.state.settings.storage_root or None,
        crossref=EmptyMetadataClient(),
        openalex=EmptyMetadataClient(),
        doaj=EmptyMetadataClient(),
        settings=app.state.settings,
    )
    assert status == RunStatus.FAILED
    async with app.state.session_factory() as session:
        refreshed = await session.get(Run, run.id)
        assert refreshed is not None
        assert refreshed.status == RunStatus.FAILED
        assert refreshed.error_code == "INTERNAL"
        assert refreshed.finished_at is not None
        failures = list(
            await session.scalars(
                sa.select(RunEvent).where(
                    RunEvent.run_id == run.id,
                    RunEvent.type == "error",
                )
            )
        )
    assert failures and failures[0].payload["code"] == "INTERNAL"


@pytest.mark.parametrize(
    ("options", "expected_error"),
    [
        ({"consent": False}, "POLICY_VIOLATION"),
        ({"ruleset_id": uuid.uuid4()}, "RULESET_NOT_FOUND"),
        ({"draft_file": False}, "DOCUMENT_NOT_FOUND"),
    ],
)
async def test_process_run_marks_failed_with_contract_error(
    app: Any,
    options: dict[str, Any],
    expected_error: str,
) -> None:
    project, run = await _queued_run(app, **options)
    assert await _process(app, run.id) == RunStatus.FAILED
    async with app.state.session_factory() as session:
        refreshed = await session.get(Run, run.id)
        assert refreshed is not None
        assert refreshed.status == RunStatus.FAILED
        assert refreshed.error_code == expected_error
        assert refreshed.finished_at is not None
        audits = list(
            await session.scalars(
                sa.select(AuditLog).where(
                    AuditLog.action == "run.failed",
                    AuditLog.run_id == run.id,
                )
            )
        )
        assert audits
        assert audits[-1].metadata_.get("error_code") == expected_error
        assert await session.scalar(sa.select(sa.func.count()).select_from(Finding)) == 0
        assert await session.scalar(sa.select(sa.func.count()).select_from(Approval)) == 0
        stored_project = await session.get(Project, project.id)
        assert stored_project is not None
        assert stored_project.status != ProjectStatus.CHECKING


async def test_lifespan_starts_and_cancels_worker(app: Any) -> None:
    async with app.router.lifespan_context(app):
        assert app.state.agent_graph is not None


def test_psycopg_url_strips_asyncpg_driver_and_keeps_password() -> None:
    converted = _psycopg_url("postgresql+asyncpg://user:rahasia@db.example:6543/telisik")
    assert converted == "postgresql://user:rahasia@db.example:6543/telisik"


def test_project_meta_tanpa_tenggat_memakai_tahun_wib() -> None:
    from app.services.job_worker import _project_meta
    from app.services.run_view import WIB

    project = Project(
        id=uuid.uuid4(),
        owner_id=uuid.uuid4(),
        title="Proyek Tanpa Tenggat",
        scheme_code="",
        scheme_name="",
        institution=INSTITUTION,
        proposal_type=ProposalType.PENELITIAN,
        deadline_at=None,
        status=ProjectStatus.DRAFT,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )

    meta = _project_meta(project, None)

    assert meta["scheme_code"] == ""
    assert meta["institution"] == INSTITUTION
    assert meta["year"] == datetime.now(UTC).astimezone(WIB).year
    assert meta["guide_document_id"] is None
