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
from app.db.models import (
    Approval,
    ApprovalDecision,
    ApprovalTarget,
    AuditLog,
    Project,
    Revision,
    RevisionStatus,
    Run,
    RunStatus,
    User,
)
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


async def pending_gate2(session: AsyncSession, run: Run) -> dict[str, Any] | None:
    """Bentuk data paket untuk pratinjau Gerbang 2 (dipakai ``pending_approvals``)."""
    approval = await _load_gate2_approval(session, run.id)
    if approval is None:
        return None
    # Paket sudah dibuat di subfase 4.1/4.3; di sini hanya kembalikan tanda otorisasi.
    return {
        "authorized": True,
        "required_role": "peninjau",
        "package": None,  # diisi setelah 4.1 menulis revisi dan 4.3 membangun paket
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
    session.add(
        AuditLog(
            project_id=project.id,
            run_id=run.id,
            actor_id=actor.id,
            action=action,
            target_type="run",
            target_id=run.id,
            metadata_={
                "decision": decision.value,
                "note": note,
            },
            created_at=datetime.now(UTC),
        )
    )


async def decide_gate2(
    session: AsyncSession,
    run: Run,
    project: Project,
    actor: User,
    decision: str,
    note: str | None,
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

    now = datetime.now(UTC)

    if decided == ApprovalDecision.AUTHORIZE:
        if existing is None:
            session.add(
                Approval(
                    project_id=project.id,
                    run_id=run.id,
                    gate=GATE2,
                    actor_id=actor.id,
                    actor_role=actor.role,
                    target_type=ApprovalTarget.PACKAGE,
                    target_id=None,
                    decision=ApprovalDecision.AUTHORIZE,
                    note=note,
                    edited_payload=None,
                    created_at=now,
                )
            )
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
                note=note,
                edited_payload=None,
                created_at=now,
            )
        )
        run.status = RunStatus.REJECTED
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

    _audit_gate2(session, run, project, actor, decided, note)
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
