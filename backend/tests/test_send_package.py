"""Uji tool send_package (subfase 4.3).

Deterministik, tanpa jaringan (mode test email), tanpa model AI.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa

from app.db.models import (
    Approval,
    ApprovalDecision,
    ApprovalTarget,
    Artifact,
    ArtifactKind,
    AuditLog,
    Project,
    Revision,
    RevisionStatus,
    Run,
    RunStatus,
)
from app.services.package import STORAGE_ROOT as PACKAGE_STORAGE_ROOT
from app.tools.send_package import send_package


@pytest.mark.asyncio
async def test_send_package_tanpa_otorisasi_ditolak(app: Any) -> None:
    """Tanpa approval gate2 authorize, tool menolak."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        project = await session.get(Project, run.project_id)
        revision = Revision(
            id=uuid.uuid4(),
            project_id=project.id,
            run_id=run.id,
            base_document_id=app.state.dataset.draft_doc.id,
            output_document_id=app.state.dataset.draft_doc.id,
            status=RevisionStatus.DRAFT,
            diff=[],
        )
        session.add(revision)
        await session.commit()
        run_id = run.id

    result = await send_package(
        app.state.session_factory,
        run_id=run_id,
        recipient="kotak-uji@telisik.example",
        settings=app.state.settings,
    )

    assert not result["ok"]
    assert result["error"]["code"] == "APPROVAL_REQUIRED"


@pytest.mark.asyncio
async def test_send_package_dengan_otorisasi_berhasil(app: Any) -> None:
    """Dengan approval gate2 authorize, tool berhasil kirim (mode test)."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        project = await session.get(Project, run.project_id)
        revision = Revision(
            id=uuid.uuid4(),
            project_id=project.id,
            run_id=run.id,
            base_document_id=app.state.dataset.draft_doc.id,
            output_document_id=app.state.dataset.draft_doc.id,
            status=RevisionStatus.DRAFT,
            diff=[
                {
                    "finding_id": "dummy",
                    "element": "margin_kiri",
                    "before": "2,54 cm",
                    "after": "3,00 cm",
                }
            ],
        )
        session.add(revision)
        # Approval gate2 authorize
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        run_id = run.id

    result = await send_package(
        app.state.session_factory,
        run_id=run_id,
        recipient="kotak-uji@telisik.example",
        settings=app.state.settings,
    )

    assert result["ok"]
    assert result["data"]["artifact_kind"] == "package_zip"
    assert "artifact_id" in result["data"]
    assert "package_sha256" in result["data"]
    assert len(result["data"]["package_sha256"]) == 64
    assert result["data"]["email"]["provider"] == "test"
    assert result["data"]["email"]["to"] == "kotak-uji@telisik.example"

    # Verifikasi artifact tersimpan
    async with app.state.session_factory() as session:
        artifact = await session.scalar(
            sa.select(Artifact).where(Artifact.kind == ArtifactKind.PACKAGE_ZIP)
        )
        run = await session.get(Run, run_id)
    assert artifact is not None
    assert artifact.sha256 == result["data"]["package_sha256"]
    assert run.status == RunStatus.COMPLETED


@pytest.mark.asyncio
async def test_send_package_penerima_tidak_diizinkan_ditolak(app: Any) -> None:
    """Recipient di luar allowlist ditolak."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        project = await session.get(Project, run.project_id)
        revision = Revision(
            id=uuid.uuid4(),
            project_id=project.id,
            run_id=run.id,
            base_document_id=app.state.dataset.draft_doc.id,
            output_document_id=app.state.dataset.draft_doc.id,
            status=RevisionStatus.DRAFT,
            diff=[],
        )
        session.add(revision)
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        run_id = run.id

    result = await send_package(
        app.state.session_factory,
        run_id=run_id,
        recipient="hacker@evil.com",
        settings=app.state.settings,
    )

    assert not result["ok"]
    assert result["error"]["code"] == "POLICY_VIOLATION"


@pytest.mark.asyncio
async def test_send_package_tanpa_revisi_ditolak(app: Any) -> None:
    """Tanpa revisi untuk run, tool menolak."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        project = await session.get(Project, run.project_id)
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        run_id = run.id

    result = await send_package(
        app.state.session_factory,
        run_id=run_id,
        recipient="kotak-uji@telisik.example",
        settings=app.state.settings,
    )

    assert not result["ok"]
    assert result["error"]["code"] == "REVISION_NOT_FOUND"


@pytest.mark.asyncio
async def test_send_package_run_tidak_ditemukan_ditolak(app: Any) -> None:
    """Run ID tidak ada ditolak."""
    result = await send_package(
        app.state.session_factory,
        run_id=uuid.uuid4(),
        recipient="kotak-uji@telisik.example",
        settings=app.state.settings,
    )

    assert not result["ok"]
    assert result["error"]["code"] == "RUN_NOT_FOUND"


@pytest.mark.asyncio
async def test_send_package_penanda_test_memakai_allowlist(
    app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Penanda ``test`` dipetakan ke alamat allowlist, bukan ditolak."""
    monkeypatch.setenv("EMAIL_TEST_RECIPIENTS", "kotak-uji@telisik.example")
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        project = await session.get(Project, run.project_id)
        session.add(
            Revision(
                id=uuid.uuid4(),
                project_id=project.id,
                run_id=run.id,
                base_document_id=app.state.dataset.draft_doc.id,
                output_document_id=app.state.dataset.draft_doc.id,
                status=RevisionStatus.DRAFT,
                diff=[],
            )
        )
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        run_id = run.id

    result = await send_package(
        app.state.session_factory, run_id=run_id, settings=app.state.settings
    )

    assert result["ok"]
    assert result["data"]["email"]["to"] == "kotak-uji@telisik.example"


@pytest.mark.asyncio
async def test_send_package_ulang_run_selesai_ditolak_tanpa_surel(
    app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run completed tidak dikirimi surel ganda dan artefak tidak bertambah."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        project = await session.get(Project, run.project_id)
        session.add(
            Revision(
                id=uuid.uuid4(),
                project_id=project.id,
                run_id=run.id,
                base_document_id=app.state.dataset.draft_doc.id,
                output_document_id=app.state.dataset.draft_doc.id,
                status=RevisionStatus.DRAFT,
                diff=[],
            )
        )
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        run_id = run.id

    first = await send_package(
        app.state.session_factory, run_id=run_id, settings=app.state.settings
    )
    assert first["ok"]

    async def unexpected_email(_settings: Any, **_kwargs: Any) -> dict[str, Any]:
        raise AssertionError("Surel tidak boleh dikirim ulang.")

    monkeypatch.setattr("app.tools.send_package.send_package_email", unexpected_email)
    second = await send_package(
        app.state.session_factory, run_id=run_id, settings=app.state.settings
    )

    assert not second["ok"]
    assert second["error"]["code"] == "ALREADY_SENT"
    assert second["error"]["retryable"] is False
    async with app.state.session_factory() as session:
        artifact_count = int(
            await session.scalar(
                sa.select(sa.func.count()).select_from(Artifact).where(Artifact.run_id == run_id)
            )
            or 0
        )
    assert artifact_count == 2


@pytest.mark.asyncio
async def test_kegagalan_smtp_membuang_pdf_dan_paket(
    app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PDF dibuat sebelum SMTP; kegagalan SMTP tidak meninggalkan artefak."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        project = await session.get(Project, run.project_id)
        session.add(
            Revision(
                id=uuid.uuid4(),
                project_id=project.id,
                run_id=run.id,
                base_document_id=app.state.dataset.draft_doc.id,
                output_document_id=app.state.dataset.draft_doc.id,
                status=RevisionStatus.DRAFT,
                diff=[],
            )
        )
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        run_id = run.id
        project_id = project.id

    report_id = uuid.uuid5(uuid.NAMESPACE_URL, f"telisik:report:{run_id}")
    report_path = (
        Path(app.state.settings.storage_root) / f"projects/{project_id}/artifacts/{report_id}.pdf"
    )
    package_path = PACKAGE_STORAGE_ROOT / f"paket_{run_id}.zip"

    seen: dict[str, bool] = {}

    async def fail_email(_settings: Any, **_kwargs: Any) -> dict[str, Any]:
        seen["report"] = report_path.exists()
        seen["package"] = package_path.exists()
        raise RuntimeError("SMTP gagal")

    monkeypatch.setattr("app.tools.send_package.send_package_email", fail_email)

    result = await send_package(
        app.state.session_factory, run_id=run_id, settings=app.state.settings
    )

    assert seen == {"report": True, "package": True}
    assert not result["ok"]
    assert result["error"]["code"] == "DEPENDENCY_UNAVAILABLE"
    assert result["error"]["retryable"] is True
    assert not report_path.exists()
    assert not package_path.exists()
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        artifact_count = int(
            await session.scalar(
                sa.select(sa.func.count()).select_from(Artifact).where(Artifact.run_id == run_id)
            )
            or 0
        )
        audit_count = int(
            await session.scalar(
                sa.select(sa.func.count()).select_from(AuditLog).where(AuditLog.run_id == run_id)
            )
            or 0
        )
    assert run.status == RunStatus.RUNNING
    assert artifact_count == 0
    assert audit_count == 0


@pytest.mark.asyncio
async def test_send_package_run_dibatalkan_ditolak_tanpa_surel(
    app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run cancelled atau rejected tidak boleh dikirim walau otorisasi ada."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.CANCELLED
        project = await session.get(Project, run.project_id)
        session.add(
            Revision(
                id=uuid.uuid4(),
                project_id=project.id,
                run_id=run.id,
                base_document_id=app.state.dataset.draft_doc.id,
                output_document_id=app.state.dataset.draft_doc.id,
                status=RevisionStatus.DRAFT,
                diff=[],
            )
        )
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        run_id = run.id

    async def unexpected_email(_settings: Any, **_kwargs: Any) -> dict[str, Any]:
        raise AssertionError("Surel tidak boleh dikirim untuk run cancelled.")

    monkeypatch.setattr("app.tools.send_package.send_package_email", unexpected_email)
    result = await send_package(
        app.state.session_factory, run_id=run_id, settings=app.state.settings
    )

    assert not result["ok"]
    assert result["error"]["code"] == "RUN_NOT_ACTIVE"


@pytest.mark.asyncio
async def test_kegagalan_menyiapkan_paket_membuang_berkas_baru(
    app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kegagalan sebelum SMTP tidak meninggalkan ZIP atau PDF yatim."""
    async with app.state.session_factory() as session:
        run = await session.get(Run, app.state.dataset.run.id)
        run.status = RunStatus.RUNNING
        project = await session.get(Project, run.project_id)
        session.add(
            Revision(
                id=uuid.uuid4(),
                project_id=project.id,
                run_id=run.id,
                base_document_id=app.state.dataset.draft_doc.id,
                output_document_id=app.state.dataset.draft_doc.id,
                status=RevisionStatus.DRAFT,
                diff=[],
            )
        )
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=2,
                actor_id=app.state.dataset.reviewer.id,
                actor_role=app.state.dataset.reviewer.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.AUTHORIZE,
                note="OK",
                edited_payload=None,
                created_at=datetime.now(UTC),
            )
        )
        await session.commit()
        run_id = run.id

    package_path = PACKAGE_STORAGE_ROOT / f"paket_{run_id}.zip"

    async def fail_report(*_args: Any, **_kwargs: Any) -> bytes:
        raise RuntimeError("render gagal")

    monkeypatch.setattr("app.tools.send_package.render_audit_report", fail_report)
    result = await send_package(
        app.state.session_factory, run_id=run_id, settings=app.state.settings
    )

    assert not result["ok"]
    assert result["error"]["code"] == "INTERNAL"
    assert not package_path.exists()
    async with app.state.session_factory() as session:
        artifact_count = int(
            await session.scalar(
                sa.select(sa.func.count()).select_from(Artifact).where(Artifact.run_id == run_id)
            )
            or 0
        )
    assert artifact_count == 0
