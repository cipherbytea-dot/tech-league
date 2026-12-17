"""Logika Gerbang 2: otorisasi peninjau dan pengiriman paket.

Gerbang 2 hanya untuk peninjau yang ditugaskan. Keputusan ``authorize`` memicu
pembuatan paket dan pemanggilan ``send_package``; ``reject`` menghentikan
pengiriman. Semua keputusan menulis ``approvals``, ``audit_log``, dan status run
dalam satu transaksi.

Bagian ini murni terhadap basis data: tanpa jaringan dan tanpa model AI.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import ApiError
from app.config import DEFAULT_DATA_RETENTION_DAYS
from app.db.models import (
    Approval,
    ApprovalDecision,
    ApprovalTarget,
    Artifact,
    ArtifactKind,
    Document,
    DocumentKind,
    Project,
    ProjectStatus,
    Revision,
    RevisionStatus,
    Run,
    RunStatus,
    User,
)
from app.services.audit import record_audit
from app.services.retention import extend_retention
from app.services.run_events import EventView, lock_run, record_event

GATE1 = 1
GATE2 = 2


@dataclass(frozen=True)
class Gate2DecisionResult:
    """Hasil penerapan keputusan Gerbang 2."""

    run_id: str
    status: str
    authorized: bool
    events: tuple[EventView, ...]


async def _load_gate2_approval(session: AsyncSession, run_id: UUID) -> Approval | None:
    """Ambil baris otorisasi Gerbang 2 yang sudah ada (kalau ada)."""
    statement = sa.select(Approval).where(
        Approval.run_id == run_id,
        Approval.gate == GATE2,
        Approval.decision == ApprovalDecision.AUTHORIZE,
    )
    return await session.scalar(statement)


async def latest_package_artifact(session: AsyncSession, run_id: UUID) -> Artifact | None:
    """Ambil artifact paket ZIP terbaru milik run."""
    return await session.scalar(
        sa.select(Artifact)
        .where(Artifact.run_id == run_id, Artifact.kind == ArtifactKind.PACKAGE_ZIP)
        .order_by(Artifact.created_at.desc(), Artifact.id.desc())
        .limit(1)
    )


def _package_view(artifact: Artifact | None) -> dict[str, Any] | None:
    if artifact is None:
        return None
    filename = artifact.storage_key.replace("\\", "/").split("/")[-1]
    return {
        "filename": filename or f"paket_{artifact.run_id}.zip",
        "size_bytes": artifact.size_bytes,
        "sha256": artifact.sha256,
    }


async def pending_gate2(session: AsyncSession, run: Run) -> dict[str, Any] | None:
    """Bentuk data Gerbang 2: status otorisasi dan metadata paket terbaru."""
    approval = await _load_gate2_approval(session, run.id)
    artifact = await latest_package_artifact(session, run.id)
    if approval is None and artifact is None:
        return None
    return {
        "authorized": approval is not None,
        "required_role": "peninjau",
        "package": _package_view(artifact),
    }


def _validate_gate2_decision(decision: str) -> ApprovalDecision:
    if decision not in {ApprovalDecision.AUTHORIZE.value, ApprovalDecision.REJECT.value}:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Keputusan Gerbang 2 harus authorize atau reject.",
            details={"decision": decision},
        )
    return ApprovalDecision(decision)


def _normalize_gate2_note(decision: ApprovalDecision, note: str | None) -> str | None:
    """Normalisasi catatan dan mewajibkan alasan saat penolakan."""
    normalized = (note or "").strip() or None
    if decision == ApprovalDecision.REJECT and normalized is None:
        raise ApiError(
            400,
            "REJECTION_REASON_REQUIRED",
            "Alasan penolakan wajib diisi.",
        )
    return normalized


async def _has_endorsement(session: AsyncSession, project_id: UUID) -> bool:
    """Periksa apakah proyek sudah memiliki halaman pengesahan."""
    document_id = await session.scalar(
        sa.select(Document.id)
        .where(
            Document.project_id == project_id,
            Document.kind == DocumentKind.ENDORSEMENT,
        )
        .limit(1)
    )
    return document_id is not None


def _audit_gate2(
    session: AsyncSession,
    run: Run,
    project: Project,
    actor: User,
    decision: ApprovalDecision,
    note: str | None,
) -> None:
    action = {
        ApprovalDecision.AUTHORIZE: "gate2.authorized",
        ApprovalDecision.REJECT: "gate2.rejected",
    }[decision]
    record_audit(
        session,
        project_id=project.id,
        action=action,
        target_type="run",
        target_id=run.id,
        actor_id=actor.id,
        run_id=run.id,
        metadata={
            "decision": decision.value,
            "note_length": len(note or ""),
        },
        now=datetime.now(UTC),
    )


async def decide_gate2(
    session: AsyncSession,
    run: Run,
    project: Project,
    actor: User,
    decision: str,
    note: str | None,
    *,
    retention_days: int = DEFAULT_DATA_RETENTION_DAYS,
) -> Gate2DecisionResult:
    """Terapkan keputusan Gerbang 2 dalam satu transaksi.

    Pemanggil wajib ``commit`` dan menyiarkan ``events`` setelahnya.
    """
    if project.reviewer_id != actor.id:
        raise ApiError(
            403, "FORBIDDEN", "Hanya peninjau yang ditugaskan yang boleh memutuskan Gerbang 2."
        )
    if project.reviewer_id is None:
        raise ApiError(409, "REVIEWER_UNASSIGNED", "Peninjau belum ditugaskan untuk proyek ini.")

    # Kunci baris run supaya dua kiriman bersamaan tidak menulis keputusan ganda.
    run = await lock_run(session, run.id)

    existing = await _load_gate2_approval(session, run.id)
    decided = _validate_gate2_decision(decision)

    if run.status != RunStatus.AWAITING_GATE2:
        if existing is None:
            raise ApiError(409, "GATE_NOT_PENDING", "Gerbang 2 tidak sedang menunggu keputusan.")
        # Idempoten: keputusan sama dikembalikan, keputusan beda ditolak.
        if existing.decision != decided:
            raise ApiError(
                409,
                "ALREADY_DECIDED",
                "Keputusan Gerbang 2 sudah tersimpan dengan nilai berbeda.",
            )
        return Gate2DecisionResult(str(run.id), run.status.value, True, ())

    normalized_note = _normalize_gate2_note(decided, note)
    if not await _has_endorsement(session, project.id):
        raise ApiError(
            409,
            "ENDORSEMENT_REQUIRED",
            "Halaman pengesahan belum diunggah.",
        )

    now = datetime.now(UTC)
    extend_retention(project, now, retention_days)

    if decided == ApprovalDecision.AUTHORIZE:
        artifact = await latest_package_artifact(session, run.id)
        if existing is None:
            session.add(
                Approval(
                    project_id=project.id,
                    run_id=run.id,
                    gate=GATE2,
                    actor_id=actor.id,
                    actor_role=actor.role,
                    target_type=ApprovalTarget.PACKAGE,
                    target_id=artifact.id if artifact is not None else None,
                    decision=ApprovalDecision.AUTHORIZE,
                    note=normalized_note,
                    edited_payload=None,
                    created_at=now,
                )
            )
        revision = await session.scalar(
            sa.select(Revision)
            .where(Revision.run_id == run.id)
            .order_by(Revision.created_at.desc())
        )
        if revision is not None:
            revision.status = RevisionStatus.APPROVED
            revision.approved_at = now
        run.status = RunStatus.RUNNING
        events = await _record_status(
            session, run, RunStatus.RUNNING, "Otorisasi Gerbang 2 diterima; menyiapkan pengiriman."
        )
        authorized = True
    else:  # REJECT
        if existing is not None:
            # Sudah di-authorize, tidak bisa reject lagi
            raise ApiError(
                409, "ALREADY_DECIDED", "Gerbang 2 sudah diotorisasi; tidak bisa ditolak."
            )
        session.add(
            Approval(
                project_id=project.id,
                run_id=run.id,
                gate=GATE2,
                actor_id=actor.id,
                actor_role=actor.role,
                target_type=ApprovalTarget.PACKAGE,
                target_id=None,
                decision=ApprovalDecision.REJECT,
                note=normalized_note,
                edited_payload=None,
                created_at=now,
            )
        )
        run.status = RunStatus.REJECTED
        project.status = ProjectStatus.NEEDS_REVISION
        # Update revision status to REJECTED
        revision = await session.scalar(
            sa.select(Revision)
            .where(Revision.run_id == run.id)
            .order_by(Revision.created_at.desc())
        )
        if revision is not None:
            revision.status = RevisionStatus.REJECTED
        events = await _record_status(
            session, run, RunStatus.REJECTED, "Gerbang 2 ditolak; pengiriman dibatalkan."
        )
        authorized = False

    _audit_gate2(session, run, project, actor, decided, normalized_note)
    run.plan = _mark_gate2_done(run.plan)
    return Gate2DecisionResult(str(run.id), run.status.value, authorized, tuple(events))


async def _record_status(
    session: AsyncSession,
    run: Run,
    status: RunStatus,
    message: str,
) -> list[EventView]:
    return [
        await record_event(
            session,
            run,
            "status",
            message=message,
            payload={"status": status.value},
        ),
        await record_event(
            session,
            run,
            "gate",
            message="Gerbang 2 selesai." if status == RunStatus.RUNNING else "Gerbang 2 ditolak.",
            payload={"gate": GATE2, "decision": status.value},
        ),
    ]


def _mark_gate2_done(plan: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
    if not plan:
        return plan
    updated: list[dict[str, Any]] = []
    for step in plan:
        if step.get("action") == "gate2_authorize" and step.get("status") == "running":
            updated.append({**step, "status": "done"})
        else:
            updated.append(step)
    return updated
