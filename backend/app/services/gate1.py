"""Logika Gerbang 1: pratinjau keputusan dan penerapan keputusan manusia.

Gerbang 1 hanya untuk pemilik proyek. Setiap temuan berstatus ``open`` wajib
diputuskan ``accept``/``reject``/``edit`` sebelum agen boleh menulis permanen.
Keputusan menulis ``approvals``, mengubah ``findings.status``, menambah
``audit_log``, dan mengubah status run dalam satu transaksi pemanggil.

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
    Finding,
    FindingStatus,
    Project,
    ProjectStatus,
    Run,
    RunStatus,
    Severity,
    User,
)
from app.services.audit import record_audit
from app.services.gate2 import pending_gate2
from app.services.retention import extend_retention
from app.services.revision_payload import InvalidEditPayload, validate_edit_payload
from app.services.run_events import EventView, lock_run, record_event

GATE1 = 1
GATE2 = 2
OPEN_STATUSES = (FindingStatus.OPEN,)
DECIDABLE = frozenset({"accept", "reject", "edit"})
PREVIEW_BEFORE_MAX = 120
ACTION_LABELS = {
    "set_margin": "Atur margin",
    "set_font_family": "Ganti jenis huruf",
    "set_font_size": "Ganti ukuran huruf",
    "set_line_spacing": "Atur spasi baris",
    "normalize_citation_style": "Seragamkan gaya sitasi",
}


@dataclass(frozen=True)
class DecisionResult:
    """Hasil penerapan keputusan Gerbang 1."""

    run_id: str
    status: str
    executable: bool
    events: tuple[EventView, ...]


MARGIN_ELEMENTS = {
    "left": "margin_kiri",
    "right": "margin_kanan",
    "top": "margin_atas",
    "bottom": "margin_bawah",
}


def _element_name(action: str, params: dict[str, Any]) -> str:
    if action == "set_margin":
        return MARGIN_ELEMENTS.get(str(params.get("side", "")), "margin")
    return {
        "set_font_family": "jenis_huruf",
        "set_font_size": "ukuran_huruf",
        "set_line_spacing": "spasi_baris",
        "normalize_citation_style": "gaya_sitasi",
    }.get(action, action)


def _decimal(value: float, digits: int) -> str:
    """Angka desimal dengan koma, sesuai gaya teks antarmuka."""
    return f"{value:.{digits}f}".replace(".", ",")


def _after_text(action: str, params: dict[str, Any]) -> str:
    if action == "set_margin":
        return f"{_decimal(float(params.get('cm', 0)), 2)} cm"
    if action == "set_font_size":
        return f"{params.get('pt')} pt"
    if action == "set_line_spacing":
        return _decimal(float(params.get("value", 0)), 1)
    if action == "set_font_family":
        return str(params.get("family", ""))
    if action == "normalize_citation_style":
        return str(params.get("style", "")).upper()
    return ""


def suggested_action(proposal: dict[str, Any] | None) -> str:
    """Label pendek untuk tombol keputusan per temuan."""
    if not proposal:
        return "Tinjau manual; tidak ada usulan otomatis."
    action = str(proposal.get("action", ""))
    return ACTION_LABELS.get(action, "Terapkan usulan perbaikan.")


async def _load_findings(session: AsyncSession, run_id: UUID) -> list[Finding]:
    statement = (
        sa.select(Finding)
        .where(Finding.run_id == run_id)
        .order_by(
            sa.case((Finding.severity == Severity.PENGGUGUR, 0), else_=1),
            Finding.created_at,
            Finding.id,
        )
    )
    return list(await session.scalars(statement))


async def _load_approvals(session: AsyncSession, run_id: UUID) -> list[Approval]:
    statement = (
        sa.select(Approval)
        .where(Approval.run_id == run_id, Approval.gate == GATE1)
        .order_by(Approval.created_at)
    )
    return list(await session.scalars(statement))


def _finding_view(finding: Finding) -> dict[str, Any]:
    return {
        "finding_id": str(finding.id),
        "title": finding.title,
        "severity": finding.severity.value,
        "suggested_action": suggested_action(finding.proposal),
    }


def _preview_view(finding: Finding) -> dict[str, Any] | None:
    proposal = finding.proposal
    if not proposal:
        return None
    params = proposal.get("params") or {}
    action = str(proposal.get("action", ""))
    excerpt = finding.evidence.get("excerpt") if isinstance(finding.evidence, dict) else None
    return {
        "finding_id": str(finding.id),
        "element": _element_name(action, params),
        # Nilai lama baru tersedia setelah 4.1 menyimpan diff; sementara pakai bukti.
        "before": excerpt[:PREVIEW_BEFORE_MAX] if isinstance(excerpt, str) else None,
        "after": _after_text(action, params),
    }


async def pending_approvals(session: AsyncSession, run: Run) -> dict[str, Any]:
    """Bentuk respons ``GET /runs/{run_id}/approvals``."""
    findings = await _load_findings(session, run.id)
    gate1 = [item for item in findings if item.status in OPEN_STATUSES]
    gate2_data = await pending_gate2(session, run)

    if run.status == RunStatus.AWAITING_GATE1:
        pending: int | None = GATE1
    elif run.status == RunStatus.AWAITING_GATE2:
        pending = GATE2
    else:
        pending = None

    return {
        "run_id": str(run.id),
        "pending_gate": pending,
        "findings": [_finding_view(item) for item in gate1],
        "revisions_preview": [
            preview for item in gate1 if (preview := _preview_view(item)) is not None
        ],
        "gate2": gate2_data
        or {
            "authorized": False,
            "required_role": "peninjau",
            "package": None,
        },
    }


def _approval_matches(
    approval: Approval,
    decision: str,
    edited_payload: dict[str, Any] | None,
) -> bool:
    if approval.decision.value != decision:
        return False
    if decision != ApprovalDecision.EDIT.value:
        return True
    return (approval.edited_payload or None) == (edited_payload or None)


def _validate_decision(decision: str, edited_payload: dict[str, Any] | None) -> dict | None:
    if decision not in DECIDABLE:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Keputusan harus accept, reject, atau edit.",
            details={"decision": decision},
        )
    if decision == ApprovalDecision.EDIT.value:
        if edited_payload is None:
            raise ApiError(
                400,
                "VALIDATION_ERROR",
                "Keputusan edit wajib menyertakan edited_payload.",
            )
        try:
            return validate_edit_payload(edited_payload)
        except InvalidEditPayload as error:
            raise ApiError(422, "POLICY_VIOLATION", str(error)) from error
    return None


def _index_decisions(
    decisions: list[dict[str, Any]],
) -> dict[UUID, dict[str, Any]]:
    indexed: dict[UUID, dict[str, Any]] = {}
    for item in decisions:
        raw_id = item.get("finding_id")
        try:
            finding_id = UUID(str(raw_id))
        except (TypeError, ValueError) as error:
            raise ApiError(
                400,
                "VALIDATION_ERROR",
                "finding_id tidak valid.",
                details={"finding_id": str(raw_id)},
            ) from error
        if finding_id in indexed:
            raise ApiError(
                400,
                "VALIDATION_ERROR",
                "Setiap temuan hanya boleh diputuskan sekali per permintaan.",
                details={"finding_id": str(finding_id)},
            )
        indexed[finding_id] = item
    return indexed


def _is_executable(approval: Approval, finding_by_id: dict[UUID, Finding]) -> bool:
    finding = finding_by_id.get(approval.target_id) if approval.target_id else None
    if approval.decision == ApprovalDecision.EDIT:
        return approval.edited_payload is not None
    if approval.decision == ApprovalDecision.ACCEPT:
        return bool(finding and finding.proposal)
    return False


async def _record_status(
    session: AsyncSession,
    run: Run,
    status: RunStatus,
    message: str,
) -> list[EventView]:
    events = [
        await record_event(
            session,
            run,
            "status",
            message=message,
            payload={"status": status.value},
        )
    ]
    if status == RunStatus.AWAITING_GATE2:
        events.append(
            await record_event(
                session,
                run,
                "gate",
                message="Menunggu otorisasi peninjau di Gerbang 2.",
                payload={"gate": GATE2},
            )
        )
    return events


def _audit(
    session: AsyncSession,
    run: Run,
    project: Project,
    actor: User,
    accepted: int,
    edited: int,
    rejected: int,
) -> None:
    record_audit(
        session,
        project_id=project.id,
        action="gate1.decided",
        target_type="run",
        target_id=run.id,
        actor_id=actor.id,
        run_id=run.id,
        metadata={
            "accepted": accepted,
            "edited": edited,
            "rejected": rejected,
        },
        now=datetime.now(UTC),
    )


def _skip_without_findings(
    session: AsyncSession,
    run: Run,
    project: Project,
    actor: User,
) -> None:
    record_audit(
        session,
        project_id=project.id,
        action="gate1_skipped_no_findings",
        target_type="run",
        target_id=run.id,
        actor_id=actor.id,
        run_id=run.id,
        metadata={"run_id": str(run.id)},
        now=datetime.now(UTC),
    )


async def decide_gate1(
    session: AsyncSession,
    run: Run,
    project: Project,
    actor: User,
    decisions: list[dict[str, Any]],
    *,
    retention_days: int = DEFAULT_DATA_RETENTION_DAYS,
) -> DecisionResult:
    """Terapkan seluruh keputusan Gerbang 1 dalam satu transaksi.

    Pemanggil wajib ``commit`` dan menyiarkan ``events`` setelahnya. Bila
    keputusan tidak lengkap, tidak sah, atau sudah diputuskan dengan nilai
    berbeda, galat API dilempar tanpa mengubah apa pun.
    """
    if project.owner_id != actor.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang boleh memutuskan Gerbang 1.")

    # Kunci baris run supaya dua kiriman bersamaan tidak menulis keputusan ganda.
    run = await lock_run(session, run.id)
    findings = await _load_findings(session, run.id)
    finding_by_id = {finding.id: finding for finding in findings}
    incoming = _index_decisions(decisions)
    existing = await _load_approvals(session, run.id)
    existing_by_target: dict[UUID, Approval] = {
        item.target_id: item for item in existing if item.target_id is not None
    }

    if run.status != RunStatus.AWAITING_GATE1:
        return _already_resolved(run, existing, incoming)

    if not findings:
        extend_retention(project, datetime.now(UTC), retention_days)
        _skip_without_findings(session, run, project, actor)
        run.status = RunStatus.AWAITING_GATE2
        project.status = ProjectStatus.AWAITING_REVIEW
        events = await _record_status(
            session, run, RunStatus.AWAITING_GATE2, "Tidak ada temuan; gerbang dilanjutkan."
        )
        return DecisionResult(str(run.id), run.status.value, False, tuple(events))

    open_findings = [item for item in findings if item.status in OPEN_STATUSES]
    missing = [str(item.id) for item in open_findings if item.id not in incoming]
    if missing:
        raise ApiError(
            409,
            "INCOMPLETE_GATE1",
            "Masih ada temuan yang belum diputuskan.",
            details={"missing_finding_ids": missing},
        )

    unknown = [str(item) for item in incoming if item not in finding_by_id]
    if unknown:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Ada finding_id yang bukan milik pemeriksaan ini.",
            details={"unknown_finding_ids": unknown},
        )

    normalized: dict[UUID, dict[str, Any] | None] = {}
    for finding_id, item in incoming.items():
        decision = str(item.get("decision", ""))
        edited_payload = item.get("edited_payload")
        normalized[finding_id] = _validate_decision(decision, edited_payload)
        previous = existing_by_target.get(finding_id)
        if previous is not None and not _approval_matches(
            previous, decision, normalized[finding_id]
        ):
            raise ApiError(
                409,
                "ALREADY_DECIDED",
                "Temuan ini sudah diputuskan dengan nilai berbeda.",
                details={"finding_id": str(finding_id)},
            )
        if previous is None and finding_by_id[finding_id].status not in OPEN_STATUSES:
            raise ApiError(
                409,
                "ALREADY_DECIDED",
                "Temuan ini sudah diputuskan.",
                details={"finding_id": str(finding_id)},
            )

    now = datetime.now(UTC)
    extend_retention(project, now, retention_days)
    counts = {"accept": 0, "edit": 0, "reject": 0}
    for finding_id, item in incoming.items():
        decision = str(item.get("decision", ""))
        payload = normalized[finding_id]
        finding = finding_by_id[finding_id]
        previous = existing_by_target.get(finding_id)
        if previous is None:
            session.add(
                Approval(
                    project_id=project.id,
                    run_id=run.id,
                    gate=GATE1,
                    actor_id=actor.id,
                    actor_role=actor.role,
                    target_type=ApprovalTarget.FINDING,
                    target_id=finding_id,
                    decision=ApprovalDecision(decision),
                    note=item.get("note"),
                    edited_payload=payload,
                    created_at=now,
                )
            )
        finding.status = {
            "accept": FindingStatus.ACCEPTED,
            "edit": FindingStatus.EDITED,
            "reject": FindingStatus.REJECTED,
        }[decision]
        finding.updated_at = now
        counts[decision] += 1

    all_approvals = existing + [
        Approval(
            target_type=ApprovalTarget.FINDING,
            target_id=fid,
            decision=ApprovalDecision(str(item.get("decision", ""))),
            edited_payload=normalized[fid],
        )
        for fid, item in incoming.items()
        if fid not in existing_by_target
    ]
    executable = any(_is_executable(item, finding_by_id) for item in all_approvals)

    if sum(counts.values()):
        _audit(
            session,
            run,
            project,
            actor,
            accepted=counts["accept"],
            edited=counts["edit"],
            rejected=counts["reject"],
        )
    run.plan = _mark_gate_done(run.plan)
    if executable:
        run.status = RunStatus.RUNNING
        events = await _record_status(
            session,
            run,
            RunStatus.RUNNING,
            "Keputusan Gerbang 1 diterima; menyiapkan revisi.",
        )
    else:
        run.status = RunStatus.AWAITING_GATE2
        project.status = ProjectStatus.AWAITING_REVIEW
        events = await _record_status(
            session,
            run,
            RunStatus.AWAITING_GATE2,
            "Semua temuan diputuskan tanpa revisi; menuju Gerbang 2.",
        )
    return DecisionResult(str(run.id), run.status.value, executable, tuple(events))


def _already_resolved(
    run: Run,
    existing: list[Approval],
    incoming: dict[UUID, dict[str, Any]],
) -> DecisionResult:
    """Tangani pengiriman ulang keputusan setelah status run tidak lagi menunggu."""
    if not existing:
        raise ApiError(409, "GATE_NOT_PENDING", "Gerbang 1 tidak sedang menunggu keputusan.")
    stored = {item.target_id: item for item in existing if item.target_id is not None}
    if set(incoming) != set(stored):
        raise ApiError(
            409,
            "ALREADY_DECIDED",
            "Keputusan Gerbang 1 sudah tersimpan; perubahan memerlukan pemeriksaan baru.",
        )
    for finding_id, item in incoming.items():
        decision = str(item.get("decision", ""))
        payload = _validate_decision(decision, item.get("edited_payload"))
        if not _approval_matches(stored[finding_id], decision, payload):
            raise ApiError(
                409,
                "ALREADY_DECIDED",
                "Keputusan berbeda untuk temuan yang sudah diputuskan.",
                details={"finding_id": str(finding_id)},
            )
    return DecisionResult(str(run.id), run.status.value, False, ())


def _mark_gate_done(plan: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
    if not plan:
        return plan
    updated: list[dict[str, Any]] = []
    for step in plan:
        if step.get("action") == "gate1_review" and step.get("status") == "running":
            updated.append({**step, "status": "done"})
        else:
            updated.append(step)
    return updated
