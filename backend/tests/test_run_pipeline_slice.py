"""Uji irisan vertikal eksekusi run: pemicu, cek deterministik, triase, persistensi.

Deterministik, tanpa jaringan, tanpa model AI. Draf berasal dari fixtures sintetis.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import FIXTURES, auth_headers
from httpx import AsyncClient

from app.agent.graph import build_agent_graph, graph_config
from app.db.models import (
    CheckMethod,
    CitationStyle,
    Document,
    DocumentKind,
    ExtractionStrategy,
    Finding,
    Project,
    ProjectStatus,
    Rule,
    Ruleset,
    RulesetStatus,
    Run,
    RunEvent,
    RunStatus,
    Severity,
)
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.openalex import OpenAlexClient
from app.services.run_view import WIB, as_utc

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
RULES = MANIFEST["guide"]["rule_table"]["rules"]
NUMBER_FIXTURE = FIXTURES / "drafts" / "check_cases" / "number04_durasi_menyimpang.docx"
CITATION_FIXTURE = FIXTURES / "drafts" / "check_cases" / "citation02_apa_dua_arah.docx"
LANDSCAPE_FIXTURE = FIXTURES / "drafts" / "format_cases" / "case05_landscape.docx"


@pytest.fixture(autouse=True)
def _tanpa_jaringan_referensi(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ganti verifikasi referensi dengan no-op agar uji tidak memanggil sumber luar."""

    async def fake_verify(*_args: Any, **_kwargs: Any) -> int:
        return 0

    monkeypatch.setattr("app.agent.graph.verify_references", fake_verify)


async def _add_ruleset(
    app: Any,
    *,
    scheme_code: str = "PDP-2026",
    institution: str = "Universitas Contoh",
    year: int = 2026,
) -> Ruleset:
    ruleset = Ruleset(
        id=uuid.uuid4(),
        scheme_code=scheme_code,
        institution=institution,
        year=year,
        version=1,
        name="Pustaka Uji Irisan",
        status=RulesetStatus.ACTIVE,
        extraction_strategy=ExtractionStrategy.STRUCTURED,
        warnings=[],
    )
    async with app.state.session_factory() as session:
        session.add(ruleset)
        await session.flush()
        for item in RULES:
            session.add(
                Rule(
                    id=uuid.uuid4(),
                    ruleset_id=ruleset.id,
                    code=item["code"],
                    title=item["title"],
                    category=item["category"],
                    requirement=item["requirement"],
                    check_method=CheckMethod(item["check_method"]),
                    severity=Severity(item["severity"]),
                    guide_page=item["guide_page"],
                    params=item["params"],
                    is_active=True,
                )
            )
        await session.commit()
    return ruleset


async def _prepare_queued_run(
    app: Any,
    *,
    ruleset_id: uuid.UUID | None,
    fixture: Path,
) -> uuid.UUID:
    dataset = app.state.dataset
    draft_path = Path(app.state.settings.storage_root) / dataset.draft_doc.storage_key
    draft_path.parent.mkdir(parents=True, exist_ok=True)
    draft_path.write_bytes(fixture.read_bytes())
    async with app.state.session_factory() as session:
        run = await session.get(Run, dataset.run.id)
        project = await session.get(Project, dataset.project.id)
        assert run is not None and project is not None
        run.status = RunStatus.QUEUED
        run.plan = None
        run.ruleset_id = ruleset_id
        run.base_document_id = dataset.draft_doc.id
        run.penggugur_open = 0
        run.catatan_open = 0
        run.readiness_score = None
        project.status = ProjectStatus.CHECKING
        project.citation_style = CitationStyle.AUTO
        await session.execute(sa.delete(RunEvent).where(RunEvent.run_id == run.id))
        await session.execute(sa.delete(Finding).where(Finding.run_id == run.id))
        await session.commit()
        return run.id


async def _invoke(app: Any, run_id: uuid.UUID) -> dict[str, Any]:
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        settings=app.state.settings,
    )
    return await graph.ainvoke({"run_id": str(run_id)}, graph_config(run_id))


@pytest.mark.asyncio
async def test_aplikasi_membangun_kelengkapan_klien_metadata(app: Any) -> None:
    assert isinstance(app.state.crossref, CrossrefClient)
    assert isinstance(app.state.openalex, OpenAlexClient)
    assert isinstance(app.state.doaj, DoajClient)


@pytest.mark.asyncio
async def test_graf_meneruskan_klien_metadata_ke_verifikasi_referensi(
    app: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[Any, Any, Any, Any]] = []

    async def fake_verify(
        _session_factory: Any,
        run_id: Any,
        *,
        crossref: Any,
        openalex: Any,
        doaj: Any,
        storage_root: str | None = None,
    ) -> int:
        calls.append((run_id, crossref, openalex, doaj))
        return 0

    monkeypatch.setattr("app.agent.graph.verify_references", fake_verify)
    ruleset = await _add_ruleset(app)
    run_id = await _prepare_queued_run(app, ruleset_id=ruleset.id, fixture=NUMBER_FIXTURE)
    crossref, openalex, doaj = object(), object(), object()
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        crossref=crossref,
        openalex=openalex,
        doaj=doaj,
    )

    await graph.ainvoke({"run_id": str(run_id)}, graph_config(run_id))

    assert calls == [(run_id, crossref, openalex, doaj)]


@pytest.mark.asyncio
async def test_graf_meneruskan_settings_dan_provider_ke_ensure_ruleset(
    app: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    async def fake_ensure(
        _session_factory: Any,
        _run_id: Any,
        *,
        storage_root: str | None = None,
        settings: Any = None,
        provider: Any = None,
    ) -> None:
        captured["settings"] = settings
        captured["provider"] = provider

    monkeypatch.setattr("app.agent.graph.ensure_ruleset", fake_ensure)
    ruleset = await _add_ruleset(app)
    run_id = await _prepare_queued_run(app, ruleset_id=ruleset.id, fixture=NUMBER_FIXTURE)
    provider = object()
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        settings=app.state.settings,
        rule_extraction_provider=provider,
    )

    await graph.ainvoke({"run_id": str(run_id)}, graph_config(run_id))

    assert captured == {"settings": app.state.settings, "provider": provider}


@pytest.mark.asyncio
async def test_irisan_vertikal_menjalankan_cek_menyimpan_temuan_dan_selesai(
    app: Any,
) -> None:
    ruleset = await _add_ruleset(app)
    run_id = await _prepare_queued_run(app, ruleset_id=ruleset.id, fixture=NUMBER_FIXTURE)

    result = await _invoke(app, run_id)

    assert "__interrupt__" not in result
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        project = await session.get(Project, app.state.dataset.project.id)
        findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == run_id)))
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )
    assert run is not None and project is not None
    assert run.status == RunStatus.COMPLETED
    assert run.finished_at is not None
    assert project.status == ProjectStatus.SUBMITTED
    assert {item.code for item in findings} == {
        "DURATION_INCONSISTENT",
        "DURATION_OVER_LIMIT",
    }
    assert run.penggugur_open == 2
    assert run.catatan_open == 0
    assert run.readiness_score == 60
    assert all(item.status.value == "accepted" for item in findings)
    assert all(item.evidence.get("guide_page") for item in findings)

    statuses = [event.payload.get("status") for event in events if event.type.value == "status"]
    assert "running" in statuses
    assert "completed" in statuses
    assert "awaiting_approval" not in statuses
    assert not any(event.type.value == "gate" for event in events)
    completed_event = next(
        event
        for event in events
        if event.type.value == "status" and event.payload.get("status") == "completed"
    )
    assert completed_event.message == "Pemeriksaan selesai."
    plan_events = [event for event in events if event.type.value == "plan"]
    assert plan_events[-1].payload["plan"] == run.plan
    assert plan_events[-1].seq > completed_event.seq
    assert len([event for event in plan_events if event.payload.get("plan") == run.plan]) == 1
    auto_result = next(
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "final_approval"
    )
    assert auto_result.message == "Seluruh temuan diputuskan otomatis; pemeriksaan dilanjutkan."
    assert auto_result.payload.get("auto") is True
    tool_results = {
        event.tool_name
        for event in events
        if event.type.value == "tool_result" and event.payload.get("status") == "done"
    }
    assert {"check_numbers", "crosscheck_citations"} <= tool_results
    calls = [event.tool_name for event in events if event.type.value == "tool_call"]
    assert "check_numbers" in calls and "crosscheck_citations" in calls


@pytest.mark.asyncio
async def test_langkah_alat_yang_jalan_ditandai_done_di_rencana(app: Any) -> None:
    """Alat yang benar-benar jalan harus ``done``, bukan ``Dilewati``.

    Graf murni menutup seluruh langkah non-skipped setelah run mencapai
    ``completed``, termasuk langkah verifikasi yang tidak dipanggil tanpa klien.
    """
    ruleset = await _add_ruleset(app)
    run_id = await _prepare_queued_run(app, ruleset_id=ruleset.id, fixture=NUMBER_FIXTURE)

    await _invoke(app, run_id)

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert run is not None
    plan = {step["action"]: step["status"] for step in (run.plan or [])}
    assert plan["read_document"] == "done"
    assert plan["measure_format"] == "done"
    assert plan["build_checklist"] == "done"
    assert plan["check_compliance"] == "done"
    assert plan["crosscheck_citations"] == "done"
    assert plan["check_numbers"] == "done"
    assert plan["final_approval"] == "done"
    assert plan["query_crossref"] == "done"
    assert all(status == "done" for status in plan.values() if status != "skipped")


@pytest.mark.asyncio
async def test_fase1_menyimpan_temuan_kepatuhan_format(app: Any) -> None:
    """Fase 1: pelanggaran format (kertas landscape) tersimpan sebagai temuan."""
    ruleset = await _add_ruleset(app)
    run_id = await _prepare_queued_run(app, ruleset_id=ruleset.id, fixture=LANDSCAPE_FIXTURE)

    await _invoke(app, run_id)

    async with app.state.session_factory() as session:
        findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == run_id)))
    codes = {item.code for item in findings}
    assert "PAPER_SIZE" in codes
    paper = next(item for item in findings if item.code == "PAPER_SIZE")
    assert paper.severity == Severity.PENGGUGUR
    assert paper.status.value == "accepted"
    # Ukuran halaman tidak punya aksi revisi otomatis; ditinjau manual.
    assert paper.proposal is None


@pytest.mark.asyncio
async def test_fase1_tanpa_ruleset_langkah_ruleset_dan_kepatuhan_dilewati(app: Any) -> None:
    """Tanpa ruleset, ``build_checklist`` dan ``check_compliance`` jujur ``skipped``."""
    run_id = await _prepare_queued_run(app, ruleset_id=None, fixture=CITATION_FIXTURE)

    await _invoke(app, run_id)

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert run is not None
    plan = {step["action"]: step["status"] for step in (run.plan or [])}
    assert plan["read_document"] == "done"
    assert plan["measure_format"] == "done"
    assert plan["build_checklist"] == "skipped"
    assert plan["check_compliance"] == "skipped"
    assert plan["crosscheck_citations"] == "done"
    assert plan["check_numbers"] == "skipped"


@pytest.mark.asyncio
async def test_check_numbers_tanpa_ruleset_ditandai_skipped(app: Any) -> None:
    """Tanpa ruleset, langkah ``check_numbers`` tidak dijalankan dan ditandai ``skipped``."""
    run_id = await _prepare_queued_run(app, ruleset_id=None, fixture=CITATION_FIXTURE)

    await _invoke(app, run_id)

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert run is not None
    plan = {step["action"]: step["status"] for step in (run.plan or [])}
    assert plan["check_numbers"] == "skipped"
    assert plan["crosscheck_citations"] == "done"


@pytest.mark.asyncio
async def test_lintas_cek_sitasi_menyimpan_temuan_dua_arah(app: Any) -> None:
    ruleset = await _add_ruleset(app)
    run_id = await _prepare_queued_run(app, ruleset_id=ruleset.id, fixture=CITATION_FIXTURE)

    await _invoke(app, run_id)

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == run_id)))
    assert run is not None
    assert run.status == RunStatus.COMPLETED
    assert {item.code for item in findings} == {
        "SITASI_TANPA_RUJUKAN",
        "RUJUKAN_TIDAK_DIKUTIP",
    }
    assert all(item.status.value == "accepted" for item in findings)
    assert run.penggugur_open == 2
    assert run.readiness_score == 60
    assert all(item.severity == Severity.PENGGUGUR for item in findings)


@pytest.mark.asyncio
async def test_pemicu_run_menjadwalkan_eksekusi_graf_sampai_temuan_tampil(
    app: Any,
    client: AsyncClient,
) -> None:
    owner = app.state.dataset.owner
    now = datetime.now(UTC)
    # Tenggat menentukan tahun proyek (WIB); ruleset harus memakai tahun yang sama
    # agar tetap cocok walau tenggat melewati pergantian tahun.
    deadline_at = now + timedelta(days=10)
    ruleset = await _add_ruleset(app, year=as_utc(deadline_at).astimezone(WIB).year)
    project = Project(
        id=uuid.uuid4(),
        owner_id=owner.id,
        title="Proposal Uji Pemicu",
        scheme_code="PDP-2026",
        scheme_name="Penelitian Dosen Pemula",
        institution="Universitas Contoh",
        deadline_at=deadline_at,
        status=ProjectStatus.DRAFT,
        goal=None,
        data_consent_at=now - timedelta(hours=1),
        retention_expires_at=now + timedelta(days=7),
        citation_style=CitationStyle.AUTO,
        created_at=now,
        updated_at=now,
    )
    storage_key = f"projects/{project.id}/draft/proposal_v1.docx"
    draft_path = Path(app.state.settings.storage_root) / storage_key
    draft_path.parent.mkdir(parents=True, exist_ok=True)
    draft_path.write_bytes((FIXTURES / "drafts" / "proposal_fiktif_v1.docx").read_bytes())
    document = Document(
        id=uuid.uuid4(),
        project_id=project.id,
        kind=DocumentKind.DRAFT,
        version_label="v1",
        original_filename="proposal_v1.docx",
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        size_bytes=draft_path.stat().st_size,
        sha256="b" * 64,
        storage_key=storage_key,
        page_count=10,
        uploaded_by=owner.id,
        created_at=now,
    )
    async with app.state.session_factory() as session:
        session.add(project)
        await session.flush()
        session.add(document)
        await session.commit()

    response = await client.post(
        f"/api/v1/projects/{project.id}/runs",
        json={
            "goal": "Periksa proposal saya.",
            "ruleset_id": str(ruleset.id),
            "draft_document_id": str(document.id),
        },
        headers=auth_headers(app, owner),
    )

    assert response.status_code == 202
    run_id = response.json()["run_id"]
    tasks = list(getattr(app.state, "background_tasks", set()))
    if tasks:
        await asyncio.gather(*tasks)

    headers = auth_headers(app, owner)
    detail = await client.get(f"/api/v1/runs/{run_id}", headers=headers)
    events = await client.get(f"/api/v1/runs/{run_id}/events", headers=headers)
    approvals = await client.get(f"/api/v1/runs/{run_id}/approvals", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["status"] == "completed"
    assert detail.json()["penggugur_open"] > 0
    assert detail.json()["readiness_score"] < 100
    assert approvals.status_code == 200
    assert approvals.json()["status"] == "completed"
    assert approvals.json()["pending_approval"] is False
    assert approvals.json()["findings"] == []
    event_types = [item["type"] for item in events.json()["items"]]
    assert "tool_call" in event_types and "tool_result" in event_types
    assert "gate" not in event_types
    assert events.json()["items"][0]["payload"]["status"] == "queued"
    statuses = [
        item["payload"].get("status") for item in events.json()["items"] if item["type"] == "status"
    ]
    assert "awaiting_approval" not in statuses
