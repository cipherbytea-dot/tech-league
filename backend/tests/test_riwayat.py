"""Uji Fase 3.7: audit, linimasa versi, artifact, PDF, dan hapus proyek.

Seluruh data sintetis. Tidak ada jaringan atau model AI.
"""

from __future__ import annotations

import io
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pdfplumber
import pytest
import sqlalchemy as sa
from conftest import FIXTURES, auth_headers
from httpx import AsyncClient

from app.db.models import (
    Artifact,
    ArtifactKind,
    AuditLog,
    Document,
    DocumentKind,
    ExtractionStrategy,
    Project,
    ProjectStatus,
    Revision,
    RevisionStatus,
    Ruleset,
    RulesetStatus,
    Run,
    RunStatus,
    User,
)
from app.services.audit import record_audit
from app.services.project_deletion import _stage_files, purge_expired_projects
from app.services.report_pdf import render_audit_report, save_report_artifact

BASE_TIME = datetime(2026, 12, 10, 8, 0, tzinfo=UTC)
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class RecordingCheckpointer:
    """Pencatat penghapusan thread LangGraph untuk uji privasi."""

    def __init__(self) -> None:
        self.deleted: list[str] = []

    async def adelete_thread(self, thread_id: str) -> None:
        self.deleted.append(thread_id)


def _project(owner: User, *, key: str = "riwayat") -> Project:
    now = datetime.now(UTC)
    return Project(
        id=uuid.uuid4(),
        owner_id=owner.id,
        title=f"Proposal {key}",
        scheme_code="PDP-2026",
        scheme_name="Penelitian Dosen Pemula 2026",
        institution="Universitas Contoh",
        deadline_at=now + timedelta(days=10),
        status=ProjectStatus.DRAFT,
        goal="Periksa proposal.",
        data_consent_at=now,
        retention_expires_at=now + timedelta(days=7),
        created_at=now,
        updated_at=now,
    )


def _document(
    project: Project,
    owner: User,
    *,
    label: str,
    filename: str,
    when: datetime = BASE_TIME,
) -> Document:
    return Document(
        id=uuid.uuid4(),
        project_id=project.id,
        kind=DocumentKind.DRAFT,
        version_label=label,
        original_filename=filename,
        mime_type=DOCX_MIME,
        size_bytes=128,
        sha256=uuid.uuid4().hex * 2,
        storage_key=f"projects/{project.id}/draft/{uuid.uuid4()}.docx",
        uploaded_by=owner.id,
        created_at=when,
    )


def _run(
    project: Project,
    owner: User,
    *,
    base_document_id: uuid.UUID,
    when: datetime = BASE_TIME,
    status: RunStatus = RunStatus.COMPLETED,
) -> Run:
    return Run(
        id=uuid.uuid4(),
        project_id=project.id,
        base_document_id=base_document_id,
        goal="Periksa proposal.",
        status=status,
        plan=[],
        penggugur_open=1,
        catatan_open=2,
        readiness_score=70,
        created_by=owner.id,
        started_at=when,
        finished_at=when + timedelta(minutes=1),
        created_at=when,
    )


@pytest.mark.asyncio
async def test_audit_endpoint_menampilkan_aktor_dan_urutan_terbaru(
    app: Any, client: AsyncClient
) -> None:
    """Audit terbaru lebih dulu; aktor pengguna dan sistem diidentifikasi."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="aktor")
        session.add(project)
        await session.flush()
        record_audit(
            session,
            project_id=project.id,
            action="project.created",
            target_type="project",
            target_id=project.id,
            actor_id=owner.id,
            metadata={"scheme_code": "PDP-2026"},
            now=BASE_TIME,
        )
        record_audit(
            session,
            project_id=project.id,
            action="run.completed",
            target_type="run",
            target_id=None,
            actor_id=None,
            metadata={"finding_count": 3},
            now=BASE_TIME + timedelta(hours=1),
        )
        await session.commit()
        project_id = project.id

    response = await client.get(
        f"/api/v1/projects/{project_id}/audit",
        headers=auth_headers(app, owner),
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["action"] for item in items] == ["run.completed", "project.created"]
    assert items[0]["actor"] == {
        "id": None,
        "full_name": "Sistem Telisik",
        "role": None,
    }
    assert items[1]["actor"] == {
        "id": str(owner.id),
        "full_name": "Rani Pengusul",
        "role": "pengusul",
    }


@pytest.mark.asyncio
async def test_audit_endpoint_menolak_outsider(app: Any, client: AsyncClient) -> None:
    """Pengguna luar proyek tidak dapat membaca audit."""
    project_id = app.state.dataset.project.id
    response = await client.get(
        f"/api/v1/projects/{project_id}/audit",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_audit_metadata_membuang_isi_proposal_dan_catatan_bebas(
    app: Any, client: AsyncClient
) -> None:
    """Metadata audit hanya menerima medan aman per aksi."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="sanitasi")
        session.add(project)
        await session.flush()
        record_audit(
            session,
            project_id=project.id,
            action="gate1.decided",
            target_type="project",
            target_id=project.id,
            actor_id=owner.id,
            metadata={
                "accepted": 4,
                "edited": 1,
                "rejected": 0,
                "excerpt": "isi proposal rahasia",
                "note": "catatan bebas",
                "proposal": "draf mentah",
            },
            now=BASE_TIME,
        )
        await session.commit()
        project_id = project.id

    response = await client.get(
        f"/api/v1/projects/{project_id}/audit",
        headers=auth_headers(app, owner),
    )

    assert response.status_code == 200
    metadata = response.json()["items"][0]["metadata"]
    assert metadata == {"accepted": 4, "edited": 1, "rejected": 0}
    assert "isi proposal rahasia" not in str(metadata)
    assert "catatan bebas" not in str(metadata)


@pytest.mark.asyncio
async def test_endpoint_audit_menyaring_baris_lama_berisiko(app: Any, client: AsyncClient) -> None:
    """Baris audit lama tetap disaring saat dibaca."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="lama")
        session.add(project)
        await session.flush()
        session.add(
            AuditLog(
                project_id=project.id,
                action="gate2.rejected",
                target_type="ISI PROPOSAL RAHASIA",
                target_id=project.id,
                actor_id=owner.id,
                metadata_={
                    "decision": "reject",
                    "note_length": 18,
                    "note": "alasan proposal mentah",
                },
                created_at=BASE_TIME,
            )
        )
        session.add(
            AuditLog(
                project_id=project.id,
                action="ISI PROPOSAL RAHASIA",
                target_type="ISI PROPOSAL RAHASIA",
                target_id=project.id,
                actor_id=owner.id,
                metadata_={"note": "ISI PROPOSAL RAHASIA"},
                created_at=BASE_TIME + timedelta(minutes=1),
            )
        )
        await session.commit()
        project_id = project.id

    response = await client.get(
        f"/api/v1/projects/{project_id}/audit",
        headers=auth_headers(app, owner),
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    metadata = items[0]["metadata"]
    assert items[0]["target_type"] is None
    assert metadata == {"decision": "reject", "note_length": 18}
    assert "proposal" not in str(metadata)
    assert "ISI PROPOSAL RAHASIA" not in str(response.json())


@pytest.mark.asyncio
async def test_linimasa_memuat_label_dan_relasi_versi(app: Any, client: AsyncClient) -> None:
    """Linimasa memberi label format dan relasi dokumen tanpa menebak."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="versi")
        session.add(project)
        await session.flush()
        base = _document(project, owner, label="v1", filename="proposal_v1.docx")
        output = _document(
            project,
            owner,
            label="v2",
            filename="proposal_v2.docx",
            when=BASE_TIME + timedelta(hours=1),
        )
        session.add_all([base, output])
        await session.flush()
        run = _run(project, owner, base_document_id=base.id)
        session.add(run)
        await session.flush()
        revision = Revision(
            id=uuid.uuid4(),
            project_id=project.id,
            run_id=run.id,
            base_document_id=base.id,
            output_document_id=output.id,
            status=RevisionStatus.APPROVED,
            diff=[],
            created_at=BASE_TIME + timedelta(hours=1),
        )
        session.add(revision)
        await session.commit()
        project_id = project.id

    response = await client.get(
        f"/api/v1/projects/{project_id}/runs",
        headers=auth_headers(app, owner),
    )

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["version_label"] == "v2"
    assert item["document_format"] == "docx"
    assert item["filename"] == "proposal_v2.docx"
    assert item["base_document_id"] == str(base.id)
    assert item["output_document_id"] == str(output.id)
    assert item["is_final"] is True
    assert item["finding_count"] == 3


@pytest.mark.asyncio
async def test_lifecycle_audit_mencatat_proyek_konsent_dokumen_dan_run(
    app: Any, client: AsyncClient
) -> None:
    """Empat aktivitas utama mencatat jejak audit dalam alur API."""
    owner = app.state.dataset.owner
    headers = auth_headers(app, owner)
    create = await client.post(
        "/api/v1/projects",
        json={
            "title": "Proposal Lifecycle",
            "scheme_code": "LIFE-2027",
            "scheme_name": "Skema Lifecycle 2027",
            "institution": "Universitas Contoh",
            "deadline_at": "2027-06-30T23:59:00+07:00",
        },
        headers=headers,
    )
    assert create.status_code == 201
    project_id = create.json()["id"]

    consent = await client.post(
        f"/api/v1/projects/{project_id}/consent",
        json={"accepted": True},
        headers=headers,
    )
    assert consent.status_code == 200

    upload_headers = {**headers, "Idempotency-Key": "riwayat-lifecycle-upload"}
    upload = await client.post(
        f"/api/v1/projects/{project_id}/documents",
        data={"kind": "draft", "version_label": "v1"},
        files={
            "file": (
                "proposal_v1.docx",
                (FIXTURES / "drafts" / "proposal_fiktif_v1.docx").read_bytes(),
            )
        },
        headers=upload_headers,
    )
    assert upload.status_code == 201

    async with app.state.session_factory() as session:
        ruleset = Ruleset(
            id=uuid.uuid4(),
            scheme_code="LIFE-2027",
            institution="Universitas Contoh",
            year=2027,
            version=1,
            name="Pustaka Lifecycle",
            status=RulesetStatus.ACTIVE,
            extraction_strategy=ExtractionStrategy.STRUCTURED,
        )
        session.add(ruleset)
        await session.commit()
        ruleset_id = str(ruleset.id)

    run = await client.post(
        f"/api/v1/projects/{project_id}/runs",
        json={
            "goal": "Periksa lifecycle.",
            "ruleset_id": ruleset_id,
            "guide_document_id": None,
            "draft_document_id": upload.json()["id"],
        },
        headers=headers,
    )
    assert run.status_code == 202

    audit = await client.get(
        f"/api/v1/projects/{project_id}/audit",
        headers=headers,
    )
    assert audit.status_code == 200
    actions = {item["action"] for item in audit.json()["items"]}
    assert {
        "project.created",
        "consent.granted",
        "document.uploaded",
        "run.started",
    }.issubset(actions)


@pytest.mark.asyncio
async def test_pembatalan_run_mencatat_audit(app: Any, client: AsyncClient) -> None:
    """Pembatalan pemilik tercatat sebagai aksi run.cancelled."""
    run_id = app.state.dataset.run.id
    response = await client.post(
        f"/api/v1/runs/{run_id}/cancel",
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 202
    async with app.state.session_factory() as session:
        audit = await session.scalar(
            sa.select(AuditLog).where(
                AuditLog.run_id == run_id,
                AuditLog.action == "run.cancelled",
            )
        )
    assert audit is not None


@pytest.mark.asyncio
async def test_artifact_dapat_dilihat_oleh_anggota_proyek(app: Any, client: AsyncClient) -> None:
    """Artifact PDF hanya dibaca pemilik atau peninjau yang ditugaskan."""
    owner = app.state.dataset.owner
    reviewer = app.state.dataset.reviewer
    project = app.state.dataset.project
    artifact_id = uuid.uuid4()
    storage_key = f"projects/{project.id}/artifacts/{artifact_id}.pdf"
    path = Path(app.state.settings.storage_root) / storage_key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"%PDF-1.4\n%%EOF\n")
    async with app.state.session_factory() as session:
        session.add(
            Artifact(
                id=artifact_id,
                project_id=project.id,
                run_id=app.state.dataset.terminal_run.id,
                kind=ArtifactKind.REPORT_PDF,
                storage_key=storage_key,
                sha256="b" * 64,
                size_bytes=path.stat().st_size,
                created_at=BASE_TIME,
            )
        )
        await session.commit()

    listed = await client.get(
        f"/api/v1/projects/{project.id}/artifacts",
        headers=auth_headers(app, owner),
    )
    downloaded = await client.get(
        f"/api/v1/artifacts/{artifact_id}/file",
        headers=auth_headers(app, reviewer),
    )
    forbidden = await client.get(
        f"/api/v1/artifacts/{artifact_id}/file",
        headers=auth_headers(app, app.state.dataset.outsider),
    )

    assert listed.status_code == 200
    assert listed.json()["items"][0]["kind"] == "report_pdf"
    assert downloaded.status_code == 200
    assert downloaded.content.startswith(b"%PDF")
    assert forbidden.status_code == 403


@pytest.mark.asyncio
async def test_pdf_audit_memuat_ringkasan_tanpa_isi_proposal(
    app: Any,
) -> None:
    """PDF memuat identitas dan penafian, tetapi tidak proposal mentah."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="pdf")
        session.add(project)
        await session.flush()
        base = _document(project, owner, label="v1", filename="proposal_v1.docx")
        output = _document(project, owner, label="v2", filename="proposal_v2.docx")
        session.add_all([base, output])
        await session.flush()
        run = _run(project, owner, base_document_id=base.id)
        session.add(run)
        await session.flush()
        revision = Revision(
            id=uuid.uuid4(),
            project_id=project.id,
            run_id=run.id,
            base_document_id=base.id,
            output_document_id=output.id,
            status=RevisionStatus.APPROVED,
            diff=[
                {
                    "finding_id": "finding-1",
                    "element": "ISI PROPOSAL RAHASIA",
                    "locator": {"section": 0},
                    "before": "2,54 cm",
                    "after": "3,00 cm",
                    "confidence": "pasti",
                    "proposal": "ISI PROPOSAL RAHASIA",
                }
            ],
            created_at=BASE_TIME,
        )
        session.add(revision)
        await session.flush()

        data = await render_audit_report(session, project, run, revision)
        await session.commit()

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)

    assert data.startswith(b"%PDF")
    assert project.title in text
    assert "3,00 cm" in text
    assert "Penafian" in text
    assert "ISI PROPOSAL RAHASIA" not in text


@pytest.mark.asyncio
async def test_pdf_gagal_flush_tidak_meninggalkan_berkas(
    app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kegagalan flush artifact PDF menghapus berkas yang baru ditulis."""
    owner = app.state.dataset.owner
    async with app.state.session_factory() as session:
        project = _project(owner, key="pdf-flush")
        session.add(project)
        await session.flush()
        run = _run(project, owner, base_document_id=app.state.dataset.draft_doc.id)
        session.add(run)
        await session.flush()

        async def fail_flush(_session: Any) -> None:
            raise RuntimeError("flush gagal")

        monkeypatch.setattr(type(session), "flush", fail_flush)
        artifact_id = uuid.uuid5(uuid.NAMESPACE_URL, f"telisik:report:{run.id}")
        storage_key = f"projects/{project.id}/artifacts/{artifact_id}.pdf"
        path = Path(app.state.settings.storage_root) / storage_key

        with pytest.raises(RuntimeError, match="flush gagal"):
            await save_report_artifact(
                session,
                project,
                run,
                b"%PDF-1.4\n%%EOF\n",
                storage_root=app.state.settings.storage_root,
            )

    assert not path.exists()


@pytest.mark.asyncio
async def test_pemilik_dapat_menghapus_proyek_dan_berkas(app: Any, client: AsyncClient) -> None:
    """Hapus proyek menghapus baris dan berkas unggahan milik proyek."""
    owner = app.state.dataset.owner
    project = app.state.dataset.project
    draft_file = Path(app.state.settings.storage_root) / app.state.dataset.draft_doc.storage_key
    draft_file.parent.mkdir(parents=True, exist_ok=True)
    draft_file.write_bytes(b"docx")
    checkpointer = RecordingCheckpointer()
    app.state.agent_graph.checkpointer = checkpointer

    response = await client.delete(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(app, owner),
    )

    assert response.status_code == 204
    assert not draft_file.exists()
    assert set(checkpointer.deleted) == {
        str(app.state.dataset.run.id),
        str(app.state.dataset.terminal_run.id),
    }
    async with app.state.session_factory() as session:
        assert await session.get(Project, project.id) is None


@pytest.mark.asyncio
async def test_peninjau_tidak_dapat_menghapus_proyek(app: Any, client: AsyncClient) -> None:
    """Peninjau hanya membaca audit dan tidak menghapus proyek."""
    project_id = app.state.dataset.project.id
    response = await client.delete(
        f"/api/v1/projects/{project_id}",
        headers=auth_headers(app, app.state.dataset.reviewer),
    )
    assert response.status_code == 403


def test_stage_hapus_memulihkan_berkas_saat_rename_gagal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kegagalan pemindahan berkas tidak meninggalkan proyek tanpa isinya."""
    first = tmp_path / "pertama.pdf"
    second = tmp_path / "kedua.pdf"
    first.write_bytes(b"pertama")
    second.write_bytes(b"kedua")
    original_rename = Path.rename
    calls = 0

    def fail_second(self: Path, target: object) -> Path:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("rename gagal")
        return original_rename(self, target)

    monkeypatch.setattr(Path, "rename", fail_second)

    with pytest.raises(OSError, match="rename gagal"):
        _stage_files([first, second], "token-uji")

    assert first.read_bytes() == b"pertama"
    assert second.read_bytes() == b"kedua"


@pytest.mark.asyncio
async def test_purge_retensi_idempoten(app: Any) -> None:
    """Pembersihan retensi menghapus proyek kedaluwarsa sekali."""
    owner = app.state.dataset.owner
    now = datetime.now(UTC)
    async with app.state.session_factory() as session:
        project = _project(owner, key="kedaluwarsa")
        project.retention_expires_at = now - timedelta(minutes=1)
        session.add(project)
        await session.flush()
        document = _document(project, owner, label="v1", filename="proposal_v1.docx")
        session.add(document)
        await session.flush()
        path = Path(app.state.settings.storage_root) / document.storage_key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"docx")

        first = await purge_expired_projects(
            session,
            storage_root=app.state.settings.storage_root,
            now=now,
        )
        await session.commit()
        second = await purge_expired_projects(
            session,
            storage_root=app.state.settings.storage_root,
            now=now,
        )
        await session.commit()

    assert first.projects_deleted == 1
    assert first.files_deleted >= 1
    assert second.projects_deleted == 0
    assert not path.exists()
