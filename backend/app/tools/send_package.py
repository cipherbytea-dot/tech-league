"""Alat kirim paket final ke kotak uji tim.

Tool ke-12 dari dua belas alat kanonik. Dipanggil oleh graf setelah
otorisasi Gerbang 2 (``authorize``). Tanpa baris otorisasi, alat menolak
dengan ``APPROVAL_REQUIRED``; penerima selalu dipetakan ke allowlist
``EMAIL_TEST_RECIPIENTS``.
"""

from __future__ import annotations

import hashlib
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import sqlalchemy as sa

from app.config import load_settings
from app.db.models import (
    Approval,
    ApprovalDecision,
    Artifact,
    ArtifactKind,
    Project,
    Revision,
    Run,
    RunStatus,
)
from app.services.email import send_package_email
from app.services.package import build_package, save_package_artifact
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
) -> dict:
    """Kirim paket final ke allowlist email test.

    Args:
        session_factory: Factory untuk session database.
        run_id: ID run yang paketnya dikirim.
        recipient: Penanda simbolis ``"test"`` atau alamat allowlist. Bukan
            alamat bebas; server memetakan ke ``EMAIL_TEST_RECIPIENTS``.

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

    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return failure(
                "send_package", ToolError("RUN_NOT_FOUND", "Run tidak ditemukan."), started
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

        settings = load_settings()
        artifact = None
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
                storage_root=settings.storage_root or None,
            )
            package_size = os.path.getsize(package_path) if os.path.exists(package_path) else 0
            artifact = await save_package_artifact(
                session, project, run, package_path, package_sha256, package_size
            )
        email_result = await send_package_email(
            settings,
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

        run.status = RunStatus.COMPLETED
        run.finished_at = datetime.now(UTC)
        await session.commit()

        return success(
            "send_package",
            {
                "artifact_id": str(artifact.id),
                "artifact_kind": "package_zip",
                "package_sha256": package_sha256,
                "email": email_result,
            },
            started,
        )
