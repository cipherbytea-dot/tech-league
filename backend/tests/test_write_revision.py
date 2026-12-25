"""Uji eksekusi revisi 4.1: berkas baru, diff, endpoint, dan paket nyata.

Deterministik, tanpa jaringan, tanpa model AI. Data dan dokumen sintetis.
"""

from __future__ import annotations

import hashlib
import uuid
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import auth_headers
from docx import Document as DocxDocument
from httpx import AsyncClient

from app.agent.graph import build_agent_graph, graph_config
from app.db.models import (
    Approval,
    ApprovalDecision,
    ApprovalTarget,
    Artifact,
    ArtifactKind,
    AuditLog,
    Document,
    Finding,
    FindingStatus,
    Revision,
    RevisionStatus,
    Run,
    RunEvent,
    RunStatus,
    Severity,
)
from app.tools.write_revision import write_revision

MARGIN = {"action": "set_margin", "params": {"side": "left", "cm": 3.0}}
FONT_FAMILY = {"action": "set_font_family", "params": {"family": "Arial"}}
FONT_SIZE = {"action": "set_font_size", "params": {"pt": 12}}
LINE_SPACING = {"action": "set_line_spacing", "params": {"value": 1.15}}
CITATION = {"action": "normalize_citation_style", "params": {"style": "apa"}}


def _finding(
    run_id: uuid.UUID,
    code: str,
    proposal: dict[str, Any] | None,
    *,
    severity: Severity = Severity.PENGGUGUR,
) -> Finding:
    now = datetime.now(UTC)
    return Finding(
        id=uuid.uuid4(),
        run_id=run_id,
        code=code,
        title=f"Temuan {code}",
        description="Deskripsi temuan sintetis.",
        severity=severity,
        confidence="pasti",
        evidence={"guide_page": 2, "draft_page": 3, "excerpt": "2,54 cm"},
        status=FindingStatus.OPEN,
        proposal=proposal,
        created_at=now,
        updated_at=now,
    )


async def _prepare_findings(
    app: Any,
    specs: list[tuple[str, dict[str, Any] | None, Severity]],
) -> dict[str, Any]:
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.AWAITING_APPROVAL
        run.plan = [
            {
                "step": 1,
                "action": "final_approval",
                "label": "Persetujuan Final",
                "status": "running",
            }
        ]
        findings = []
        base_time = datetime.now(UTC)
        for index, (code, proposal, severity) in enumerate(specs):
            finding = _finding(run.id, code, proposal, severity=severity)
            finding.created_at = base_time + timedelta(microseconds=index)
            session.add(finding)
            findings.append(finding)
        await session.commit()
        return {
            "run_id": run.id,
            "findings": [
                {"id": item.id, "code": item.code, "proposal": item.proposal} for item in findings
            ],
        }


async def _decide(
    client: AsyncClient,
    app: Any,
    run_id: uuid.UUID,
    decisions: list[dict[str, Any]],
) -> Any:
    return await client.post(
        f"/api/v1/runs/{run_id}/final-approval",
        json={"decisions": decisions},
        headers={
            **auth_headers(app, app.state.dataset.owner),
            "Idempotency-Key": "kunci-revisi-0001",
        },
    )


async def _seed_direct_decisions(
    app: Any,
    specs: list[tuple[str, dict[str, Any] | None, str]],
) -> dict[str, Any]:
    """Siapkan temuan dan approval langsung tanpa menjalankan graf."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        findings = []
        base_time = datetime.now(UTC)
        for index, (code, proposal, decision) in enumerate(specs):
            finding = _finding(run.id, code, proposal)
            finding.created_at = base_time + timedelta(microseconds=index)
            finding.status = {
                "accept": FindingStatus.ACCEPTED,
                "edit": FindingStatus.EDITED,
                "reject": FindingStatus.REJECTED,
            }[decision]
            session.add(finding)
            payload = (
                {
                    "action": "set_font_size",
                    "params": {"pt": 11},
                }
                if decision == "edit"
                else None
            )
            session.add(
                Approval(
                    project_id=run.project_id,
                    run_id=run.id,
                    gate=1,
                    actor_id=app.state.dataset.owner.id,
                    actor_role=app.state.dataset.owner.role,
                    target_type=ApprovalTarget.FINDING,
                    target_id=finding.id,
                    decision=ApprovalDecision(decision),
                    note=None,
                    edited_payload=payload,
                    created_at=datetime.now(UTC),
                )
            )
            findings.append(finding)
        await session.commit()
        return {"run_id": run.id, "findings": [{"id": f.id} for f in findings]}


def _draft_path(app: Any) -> Path:
    root = Path(app.state.settings.storage_root)
    return root / app.state.dataset.draft_doc.storage_key


@pytest.mark.asyncio
async def test_revisi_menerapkan_aksi_dan_asli_tetap_utuh(app: Any, client: AsyncClient) -> None:
    ids = await _prepare_findings(
        app,
        [
            ("MARGIN_KIRI", MARGIN, Severity.PENGGUGUR),
            ("UKURAN_HURUF", FONT_SIZE, Severity.CATATAN),
            ("SPASI_BARIS", LINE_SPACING, Severity.CATATAN),
            ("GAYA_SITASI", CITATION, Severity.CATATAN),
            ("MANUAL", None, Severity.CATATAN),
        ],
    )
    original_path = _draft_path(app)
    original_bytes = original_path.read_bytes()
    original_sha = hashlib.sha256(original_bytes).hexdigest()
    decisions = [
        {"finding_id": str(ids["findings"][0]["id"]), "decision": "accept"},
        {
            "finding_id": str(ids["findings"][1]["id"]),
            "decision": "edit",
            "edited_payload": {"action": "set_font_size", "params": {"pt": 11}},
        },
        {"finding_id": str(ids["findings"][2]["id"]), "decision": "accept"},
        {"finding_id": str(ids["findings"][3]["id"]), "decision": "accept"},
        {"finding_id": str(ids["findings"][4]["id"]), "decision": "reject"},
    ]

    response = await _decide(client, app, ids["run_id"], decisions)

    assert response.status_code == 202
    assert response.json()["status"] == "completed"
    assert hashlib.sha256(original_path.read_bytes()).hexdigest() == original_sha
    assert original_path.read_bytes() == original_bytes

    async with app.state.session_factory() as session:
        revisions = list(
            await session.scalars(sa.select(Revision).where(Revision.run_id == ids["run_id"]))
        )
        output = await session.get(Document, revisions[0].output_document_id)
        base = await session.get(Document, revisions[0].base_document_id)
        audit = list(
            await session.scalars(sa.select(AuditLog).where(AuditLog.run_id == ids["run_id"]))
        )
        artifact = await session.scalar(
            sa.select(Artifact).where(
                Artifact.run_id == ids["run_id"], Artifact.kind == ArtifactKind.PACKAGE_ZIP
            )
        )
        events = list(
            await session.scalars(sa.select(RunEvent).where(RunEvent.run_id == ids["run_id"]))
        )
    assert len(revisions) == 1
    revision = revisions[0]
    assert output is not None and base is not None
    assert output.id != base.id
    assert output.version_label == "v2"
    assert output.original_filename == "proposal_v2.docx"
    assert output.storage_key != base.storage_key
    assert revision.status == RevisionStatus.DRAFT
    elements = [change["element"] for change in revision.diff]
    assert elements == [
        "margin_kiri",
        "margin_kiri",
        "ukuran_huruf",
        "ukuran_huruf",
        "spasi_baris",
        "spasi_baris",
    ]
    assert all(change["confidence"] == "pasti" for change in revision.diff)
    assert all("locator" in change for change in revision.diff)
    margin_change = revision.diff[0]
    assert margin_change["before"] == "4,00 cm"
    assert margin_change["after"] == "3,00 cm"
    assert revision.skipped_count == 1
    assert revision.warnings_count == 1
    assert any(item.action == "revision.written" for item in audit)

    output_path = Path(app.state.settings.storage_root) / output.storage_key
    assert output_path.is_file()
    assert output_path.read_bytes() != original_bytes
    document = DocxDocument(str(output_path))
    assert round(document.sections[0].left_margin.cm, 2) == 3.0
    assert document.paragraphs[0].runs[0].font.size.pt == 11.0
    assert document.paragraphs[0].paragraph_format.line_spacing == 1.15
    original_doc = DocxDocument(str(original_path))
    assert round(original_doc.sections[0].left_margin.cm, 2) == 4.0

    assert artifact is not None
    with zipfile.ZipFile(artifact.storage_key) as archive:
        packaged = archive.read("proposal_revisi.docx")
    assert packaged == output_path.read_bytes()
    tool_results = [
        event
        for event in events
        if event.tool_name == "write_revision" and event.type == "tool_result"
    ]
    assert tool_results and tool_results[-1].payload["status"] == "done"
    assert "3,00 cm" not in str(tool_results[-1].payload)


@pytest.mark.asyncio
async def test_write_revision_dry_run_tidak_menulis(app: Any) -> None:
    ids = await _seed_direct_decisions(app, [("MARGIN_KIRI", MARGIN, "accept")])
    before_files = list(Path(app.state.settings.storage_root).rglob("*"))

    result = await write_revision(
        app.state.session_factory,
        run_id=ids["run_id"],
        storage_root=app.state.settings.storage_root or None,
        dry_run=True,
    )

    assert result["ok"]
    assert len(result["data"]["diff"]) == 2
    assert result["data"]["revision_id"] is None
    assert result["data"]["original_untouched"] is True
    async with app.state.session_factory() as session:
        assert await session.scalar(sa.select(sa.func.count()).select_from(Revision)) == 0
        assert (
            await session.scalar(
                sa.select(sa.func.count())
                .select_from(Document)
                .where(Document.project_id == app.state.dataset.project.id)
            )
            == 1
        )
    assert list(Path(app.state.settings.storage_root).rglob("*")) == before_files


@pytest.mark.asyncio
async def test_write_revision_idempoten(app: Any) -> None:
    ids = await _seed_direct_decisions(app, [("MARGIN_KIRI", MARGIN, "accept")])

    first = await write_revision(
        app.state.session_factory,
        run_id=ids["run_id"],
        storage_root=app.state.settings.storage_root or None,
    )
    second = await write_revision(
        app.state.session_factory,
        run_id=ids["run_id"],
        storage_root=app.state.settings.storage_root or None,
    )
    assert first["ok"] and second["ok"]
    assert first["data"]["revision_id"] == second["data"]["revision_id"]
    async with app.state.session_factory() as session:
        assert await session.scalar(sa.select(sa.func.count()).select_from(Revision)) == 1
        revision_artifacts = list(
            await session.scalars(
                sa.select(Artifact).where(
                    Artifact.run_id == ids["run_id"],
                    Artifact.kind == ArtifactKind.REVISION_DOCX,
                )
            )
        )
        assert len(revision_artifacts) == 1


@pytest.mark.asyncio
async def test_write_revision_tanpa_persetujuan_ditolak(app: Any) -> None:
    ids = await _seed_direct_decisions(app, [("MARGIN_KIRI", MARGIN, "accept")])
    async with app.state.session_factory() as session:
        approval = await session.scalar(sa.select(Approval).where(Approval.run_id == ids["run_id"]))
        await session.delete(approval)
        await session.commit()
    denied = await write_revision(
        app.state.session_factory,
        run_id=ids["run_id"],
        storage_root=app.state.settings.storage_root or None,
    )
    assert not denied["ok"]
    assert denied["error"]["code"] == "APPROVAL_REQUIRED"


@pytest.mark.asyncio
async def test_aksi_ditolak_tidak_diterapkan_dan_revisi_tetap_terbentuk(app: Any) -> None:
    ids = await _seed_direct_decisions(app, [("MARGIN_KIRI", MARGIN, "reject")])
    result = await write_revision(
        app.state.session_factory,
        run_id=ids["run_id"],
        storage_root=app.state.settings.storage_root or None,
    )
    assert result["ok"]
    assert result["data"]["diff"] == []
    async with app.state.session_factory() as session:
        revision = await session.scalar(sa.select(Revision).where(Revision.run_id == ids["run_id"]))
        output = await session.get(Document, revision.output_document_id)
    document = DocxDocument(str(Path(app.state.settings.storage_root) / output.storage_key))
    assert round(document.sections[0].left_margin.cm, 2) == 4.0


@pytest.mark.asyncio
async def test_write_revision_pdf_ditolak_dengan_bimbingan_docx(app: Any) -> None:
    async with app.state.session_factory() as session:
        draft = await session.get(Document, app.state.dataset.draft_doc.id)
        draft.mime_type = "application/pdf"
        draft.original_filename = "proposal_v1.pdf"
        await session.commit()
    pdf_path = _draft_path(app).with_suffix(".pdf")
    pdf_path.write_bytes(b"%PDF-1.4\n% sintetis\n")
    async with app.state.session_factory() as session:
        draft = await session.get(Document, app.state.dataset.draft_doc.id)
        draft.storage_key = draft.storage_key.replace(".docx", ".pdf")
        await session.commit()
    ids = await _seed_direct_decisions(app, [("MARGIN_KIRI", MARGIN, "accept")])

    result = await write_revision(
        app.state.session_factory,
        run_id=ids["run_id"],
        storage_root=app.state.settings.storage_root or None,
    )

    assert not result["ok"]
    assert result["error"]["code"] == "UNSUPPORTED_FORMAT"
    assert "DOCX" in result["error"]["message"]


@pytest.mark.asyncio
async def test_endpoint_revisi_diff_dan_berkas_menjaga_akses(app: Any, client: AsyncClient) -> None:
    ids = await _prepare_findings(app, [("MARGIN_KIRI", MARGIN, Severity.PENGGUGUR)])
    response = await _decide(
        client,
        app,
        ids["run_id"],
        [{"finding_id": str(ids["findings"][0]["id"]), "decision": "accept"}],
    )
    assert response.status_code == 202
    owner = auth_headers(app, app.state.dataset.owner)
    outsider = auth_headers(app, app.state.dataset.outsider)
    project_id = app.state.dataset.project.id

    listing = await client.get(f"/api/v1/projects/{project_id}/revisions", headers=owner)
    assert listing.status_code == 200
    body = listing.json()
    assert body["total"] == 1
    revision_id = body["items"][0]["id"]
    assert body["items"][0]["run_id"] == str(ids["run_id"])
    assert (
        await client.get(f"/api/v1/projects/{project_id}/revisions", headers=outsider)
    ).status_code == 403

    diff = await client.get(f"/api/v1/revisions/{revision_id}/diff", headers=owner)
    assert diff.status_code == 200
    diff_body = diff.json()
    assert diff_body["base"]["version_label"] == "v1"
    assert diff_body["output"]["version_label"] == "v2"
    assert diff_body["summary"] == {"changed": 2, "skipped": 0, "warnings": 0}
    assert diff_body["changes"][0]["element"] == "margin_kiri"
    assert diff_body["changes"][0]["confidence"] == "pasti"
    assert (
        await client.get(f"/api/v1/revisions/{revision_id}/diff", headers=outsider)
    ).status_code == 403
    assert (
        await client.get(f"/api/v1/revisions/{uuid.uuid4()}/diff", headers=owner)
    ).status_code == 404

    file_response = await client.get(f"/api/v1/revisions/{revision_id}/file", headers=owner)
    assert file_response.status_code == 200
    async with app.state.session_factory() as session:
        revision = await session.get(Revision, uuid.UUID(revision_id))
        output = await session.get(Document, revision.output_document_id)
    expected = (Path(app.state.settings.storage_root) / output.storage_key).read_bytes()
    assert file_response.content == expected
    assert (
        await client.get(f"/api/v1/revisions/{revision_id}/file", headers=outsider)
    ).status_code == 403


@pytest.mark.asyncio
async def test_graf_tanpa_temuan_otomatis_melewati_persetujuan_dan_mengirim_paket(
    app: Any,
) -> None:
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.AWAITING_APPROVAL
        run.plan = [
            {
                "step": 1,
                "action": "final_approval",
                "label": "Persetujuan Final",
                "status": "running",
            }
        ]
        await session.commit()
        run_id = run.id
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        settings=app.state.settings,
    )
    result = await graph.ainvoke({"run_id": str(run_id)}, graph_config(run_id))
    assert "__interrupt__" not in result
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        audit = list(await session.scalars(sa.select(AuditLog).where(AuditLog.run_id == run_id)))
        revision = await session.scalar(sa.select(Revision).where(Revision.run_id == run_id))
        artifact = await session.scalar(
            sa.select(Artifact).where(
                Artifact.run_id == run_id,
                Artifact.kind == ArtifactKind.PACKAGE_ZIP,
            )
        )
        events = list(await session.scalars(sa.select(RunEvent).where(RunEvent.run_id == run_id)))
    assert run is not None and run.status == RunStatus.COMPLETED
    assert "final_approval_skipped_no_findings" in {item.action for item in audit}
    assert revision is not None and revision.diff == []
    assert artifact is not None and artifact.kind == ArtifactKind.PACKAGE_ZIP
    skipped = next(
        event
        for event in events
        if event.type == "tool_result" and event.tool_name == "final_approval"
    )
    assert skipped.message == "Tidak ada temuan; Persetujuan Final dilewati otomatis."
    assert skipped.payload.get("auto") is True
