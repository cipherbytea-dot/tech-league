"""Alat kirim paket final ke kotak uji tim.

Tool ke-12 dari dua belas alat kanonik. Dipanggil oleh graf setelah
otorisasi Gerbang 2 (``authorize``). Tanpa baris otorisasi, alat menolak
dengan ``APPROVAL_REQUIRED``; penerima selalu dipetakan ke allowlist
``EMAIL_TEST_RECIPIENTS``.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import sqlalchemy as sa

from app.config import Settings, load_settings
from app.db.models import (
    Approval,
    ApprovalDecision,
    Artifact,
    ArtifactKind,
    AuditLog,
    Project,
    ProjectStatus,
    Revision,
    Run,
    RunStatus,
)
from app.services.audit import record_audit
from app.services.email import send_package_email
from app.services.package import build_package, save_package_artifact
from app.services.report_pdf import render_audit_report, save_report_artifact
from app.services.run_events import lock_run
from app.services.storage import remove_storage_file
from app.tools.envelope import failure, success

SYMBOLIC_RECIPIENT = "test"
DEFAULT_TEST_RECIPIENTS = "kotak-uji@telisik.example"


class ToolError(Exception):
    """Kegagalan alat yang sudah dipetakan ke kode galat kontrak."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


def _resolve_recipient(recipient: str) -> tuple[str | None, bool]:
    """Petakan penanda penerima ke alamat allowlist.

    ``recipient`` boleh berupa penanda simbolis ``"test"`` (kontrak §6.12) atau
    alamat surel yang sudah ada di allowlist. Nilai lain ditolak.

    Returns:
        ``(alamat, diizinkan)``. ``alamat`` ``None`` bila tidak diizinkan.
    """
    allowed = [
        item.strip()
        for item in os.getenv("EMAIL_TEST_RECIPIENTS", DEFAULT_TEST_RECIPIENTS).split(",")
    ]
    allowed = [item for item in allowed if item]
    if recipient == SYMBOLIC_RECIPIENT:
        return (allowed[0] if allowed else None), bool(allowed)
    if recipient in allowed:
        return recipient, True
    return None, False


async def send_package(
    session_factory: Any,
    *,
    run_id: UUID,
    recipient: str = SYMBOLIC_RECIPIENT,
    settings: Settings | None = None,
) -> dict:
    """Kirim paket final ke allowlist email test.

    Args:
        session_factory: Factory untuk session database.
        run_id: ID run yang paketnya dikirim.
        recipient: Penanda simbolis ``"test"`` atau alamat allowlist. Bukan
            alamat bebas; server memetakan ke ``EMAIL_TEST_RECIPIENTS``.
        settings: Konfigurasi aplikasi; bila None memakai ``load_settings()``.

    Returns:
        Amplop sukses berisi ``artifact_id``, ``package_sha256``, dan detail surel.
    """
    started = time.perf_counter()

    to_address, allowed = _resolve_recipient(recipient)
    if not allowed or to_address is None:
        return failure(
            "send_package",
            ToolError("POLICY_VIOLATION", f"Penerima tidak diizinkan: {recipient}"),
            started,
        )

    resolved_settings = settings or load_settings()

    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return failure(
                "send_package", ToolError("RUN_NOT_FOUND", "Run tidak ditemukan."), started
            )
        run = await lock_run(session, run.id)
        if run.status == RunStatus.COMPLETED:
            return failure(
                "send_package",
                ToolError("ALREADY_SENT", "Paket final sudah terkirim."),
                started,
            )
        if run.status not in (RunStatus.RUNNING, RunStatus.FAILED):
            return failure(
                "send_package",
                ToolError("RUN_NOT_ACTIVE", "Run tidak dalam keadaan dapat dikirim."),
                started,
            )

        project = await session.get(Project, run.project_id)
        if project is None:
            return failure(
                "send_package", ToolError("PROJECT_NOT_FOUND", "Proyek tidak ditemukan."), started
            )

        gate2_auth = await session.scalar(
            sa.select(Approval).where(
                Approval.run_id == run_id,
                Approval.gate == 2,
                Approval.decision == ApprovalDecision.AUTHORIZE,
            )
        )
        if gate2_auth is None:
            return failure(
                "send_package",
                ToolError("APPROVAL_REQUIRED", "Belum ada otorisasi Gerbang 2."),
                started,
            )

        revision = await session.scalar(
            sa.select(Revision)
            .where(Revision.run_id == run_id)
            .order_by(Revision.created_at.desc())
        )
        if revision is None:
            return failure(
                "send_package",
                ToolError("REVISION_NOT_FOUND", "Belum ada revisi untuk dikirim."),
                started,
            )

        artifact = None
        package_created = False
        report_artifact: Artifact | None = None
        report_created = False
        package_path = ""
        package_sha256 = ""

        def cleanup_files() -> None:
            if report_created and report_artifact is not None and report_artifact.storage_key:
                try:
                    remove_storage_file(
                        report_artifact.storage_key,
                        resolved_settings.storage_root or None,
                    )
                except OSError:
                    pass
            if package_created and package_path:
                try:
                    remove_storage_file(package_path, resolved_settings.storage_root or None)
                except OSError:
                    pass

        try:
            if gate2_auth.target_id is not None:
                artifact = await session.get(Artifact, gate2_auth.target_id)
                if (
                    artifact is None
                    or artifact.kind != ArtifactKind.PACKAGE_ZIP
                    or artifact.run_id != run_id
                ):
                    return failure(
                        "send_package",
                        ToolError("POLICY_VIOLATION", "Paket terotorisasi tidak ditemukan."),
                        started,
                    )
                package_path = str(artifact.storage_key)
                package_sha256 = artifact.sha256
            else:
                artifact = await session.scalar(
                    sa.select(Artifact)
                    .where(Artifact.run_id == run_id, Artifact.kind == ArtifactKind.PACKAGE_ZIP)
                    .order_by(Artifact.created_at.desc())
                    .limit(1)
                )
                package_path = str(artifact.storage_key) if artifact is not None else ""
                package_sha256 = artifact.sha256 if artifact is not None else ""

            if artifact is not None and package_path and Path(package_path).is_file():
                digest = hashlib.sha256(Path(package_path).read_bytes()).hexdigest()
                if digest != package_sha256:
                    return failure(
                        "send_package",
                        ToolError("POLICY_VIOLATION", "Hash paket berubah setelah otorisasi."),
                        started,
                    )
            elif artifact is not None and gate2_auth.target_id is not None:
                return failure(
                    "send_package",
                    ToolError("POLICY_VIOLATION", "Berkas paket terotorisasi tidak tersedia."),
                    started,
                )
            else:
                diff = revision.diff or []
                package_path, package_sha256 = await build_package(
                    session,
                    run,
                    project,
                    revision,
                    diff,
                    storage_root=resolved_settings.storage_root or None,
                )
                package_created = True
                package_size = os.path.getsize(package_path) if os.path.exists(package_path) else 0
                artifact = await save_package_artifact(
                    session, project, run, package_path, package_sha256, package_size
                )
            moment = datetime.now(UTC)
            run.status = RunStatus.COMPLETED
            run.finished_at = moment
            project.status = ProjectStatus.SUBMITTED
            project.updated_at = moment
            completed_audit = await session.scalar(
                sa.select(AuditLog.id).where(
                    AuditLog.run_id == run.id,
                    AuditLog.action == "run.completed",
                )
            )
            if completed_audit is None:
                record_audit(
                    session,
                    project_id=project.id,
                    action="run.completed",
                    target_type="run",
                    target_id=run.id,
                    actor_id=None,
                    run_id=run.id,
                    metadata={
                        "run_id": str(run.id),
                        "revision_id": str(revision.id),
                        "artifact_id": str(artifact.id),
                        "finding_count": run.penggugur_open + run.catatan_open,
                    },
                    now=moment,
                )
            await session.flush()

            report_artifact = await session.scalar(
                sa.select(Artifact)
                .where(Artifact.run_id == run.id, Artifact.kind == ArtifactKind.REPORT_PDF)
                .order_by(Artifact.created_at.desc())
                .limit(1)
            )
            if report_artifact is None:
                report_created = True
                report_data = await render_audit_report(session, project, run, revision)
                report_artifact = await save_report_artifact(
                    session,
                    project,
                    run,
                    report_data,
                    storage_root=resolved_settings.storage_root or None,
                )
                record_audit(
                    session,
                    project_id=project.id,
                    action="artifact.report_generated",
                    target_type="artifact",
                    target_id=report_artifact.id,
                    actor_id=None,
                    run_id=run.id,
                    metadata={"artifact_id": str(report_artifact.id)},
                    now=moment,
                )
            await session.flush()
        except asyncio.CancelledError:
            await session.rollback()
            cleanup_files()
            raise
        except Exception:
            await session.rollback()
            cleanup_files()
            return failure(
                "send_package",
                ToolError(
                    "INTERNAL",
                    "Paket final gagal disiapkan. Silakan coba lagi.",
                    retryable=True,
                ),
                started,
            )

        assert artifact is not None and report_artifact is not None
        try:
            email_result = await send_package_email(
                resolved_settings,
                to=to_address,
                subject=f"[Telisik] Paket Final Proposal: {project.title}",
                body=(
                    f"Paket final untuk proyek {project.title} "
                    f"(Run: {run_id}) sudah siap.\n\n"
                    "Lampiran: proposal revisi, diff, laporan kepatuhan, dan penafian."
                ),
                attachment_path=package_path,
                attachment_filename=f"paket_{run_id}.zip",
            )
        except Exception:
            await session.rollback()
            cleanup_files()
            return failure(
                "send_package",
                ToolError(
                    "DEPENDENCY_UNAVAILABLE",
                    "Pengiriman paket gagal. Paket dapat dikirim ulang.",
                    retryable=True,
                ),
                started,
            )

        try:
            await session.commit()
        except BaseException:
            await session.rollback()
            cleanup_files()
            raise

        return success(
            "send_package",
            {
                "artifact_id": str(artifact.id),
                "artifact_kind": "package_zip",
                "package_sha256": package_sha256,
                "report_artifact_id": str(report_artifact.id),
                "email": email_result,
            },
            started,
        )
