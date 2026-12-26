"""Logika Persetujuan Final: keputusan otomatis dan jalur manual warisan.

Alur baru memutuskan seluruh temuan secara otomatis atas nama pemilik proyek
dengan penanda audit ``auto``. Jalur manual ``accept``/``edit``/``reject`` tetap
tersedia untuk run warisan yang berstatus ``awaiting_approval``. Keputusan
menulis ``approvals``, mengubah ``findings.status``, menambah ``audit_log``,
dan mengubah status run dalam satu transaksi pemanggil.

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
    AuditLog,
    Finding,
    FindingStatus,
    Project,
    Reference,
    Run,
    RunStatus,
    Severity,
    User,
)
from app.services.audit import record_audit
from app.services.retention import extend_retention
from app.services.revision_payload import InvalidEditPayload, validate_edit_payload
from app.services.run_events import EventView, lock_run, record_event

FINAL_APPROVAL_GATE = 1
OPEN_STATUSES = (FindingStatus.OPEN,)
DECIDABLE = frozenset({"accept", "reject", "edit"})
PREVIEW_BEFORE_MAX = 120
SKIP_AUDIT_ACTION = "final_approval_skipped_no_findings"
DECIDED_AUDIT_ACTION = "final_approval.decided"
PLAN_ACTION = "final_approval"
AUTO_NOTE = "Diputuskan otomatis oleh sistem."
AUTO_DECIDED_MESSAGE = "Seluruh temuan diputuskan otomatis; pemeriksaan dilanjutkan."
AUTO_SKIPPED_MESSAGE = "Tidak ada temuan; Persetujuan Final dilewati otomatis."
ACTION_LABELS = {
    "set_margin": "Atur margin",
    "set_font_family": "Ganti jenis huruf",
    "set_font_size": "Ganti ukuran huruf",
    "set_line_spacing": "Atur spasi baris",
    "normalize_citation_style": "Seragamkan gaya sitasi",
}
MARGIN_ELEMENTS = {
    "left": "margin_kiri",
    "right": "margin_kanan",
    "top": "margin_atas",
    "bottom": "margin_bawah",
}


@dataclass(frozen=True)
class DecisionResult:
    """Hasil penerapan keputusan Persetujuan Final."""

    run_id: str
    status: str
    executable: bool
    events: tuple[EventView, ...]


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
        .where(
            Approval.run_id == run_id,
            Approval.gate == FINAL_APPROVAL_GATE,
            Approval.target_type == ApprovalTarget.FINDING,
        )
        .order_by(Approval.created_at)
    )
    return list(await session.scalars(statement))


async def has_skipped_audit(session: AsyncSession, run_id: UUID) -> bool:
    """Apakah Persetujuan Final tanpa temuan sudah dicatat."""
    found = await session.scalar(
        sa.select(AuditLog.id).where(
            AuditLog.run_id == run_id,
            AuditLog.action == SKIP_AUDIT_ACTION,
        )
    )
    return found is not None


async def final_approval_complete(session: AsyncSession, run_id: UUID) -> bool:
    """Pastikan seluruh temuan punya keputusan sah atau Persetujuan Final dilewati.

    Tanpa temuan, Persetujuan Final dianggap lengkap hanya setelah audit pelewatan
    tercatat, sehingga paket tidak terkirim tanpa tindakan manusia.
    """
    findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == run_id)))
    if not findings:
        return await has_skipped_audit(session, run_id)

    approvals = {
        item.target_id: item
        for item in await session.scalars(
            sa.select(Approval).where(
                Approval.run_id == run_id,
                Approval.gate == FINAL_APPROVAL_GATE,
                Approval.target_type == ApprovalTarget.FINDING,
            )
        )
        if item.target_id is not None
    }
    for finding in findings:
        approval = approvals.get(finding.id)
        if approval is None:
            return False
        if finding.status == FindingStatus.ACCEPTED:
            if approval.decision != ApprovalDecision.ACCEPT:
                return False
        elif finding.status == FindingStatus.EDITED:
            if approval.decision != ApprovalDecision.EDIT or approval.edited_payload is None:
                return False
        elif finding.status == FindingStatus.REJECTED:
            if approval.decision != ApprovalDecision.REJECT:
                return False
        else:
            return False
    return True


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


async def _replacement_proposals(session: AsyncSession, run: Run) -> list[dict[str, Any]]:
    """Usulan pengganti aditif untuk ditampilkan saat Persetujuan Final."""
    rows = await session.scalars(
        sa.select(Reference)
        .where(
            Reference.project_id == run.project_id,
            Reference.replacement.is_not(None),
        )
        .order_by(Reference.created_at, Reference.id)
    )
    return [
        {
            "reference_id": str(row.id),
            "title": row.title,
            "status": row.status.value,
            "replacement": row.replacement,
        }
        for row in rows
    ]


async def pending_approvals(session: AsyncSession, run: Run) -> dict[str, Any]:
    """Bentuk respons ``GET /runs/{run_id}/approvals``."""
    findings = await _load_findings(session, run.id)
    open_findings = [item for item in findings if item.status in OPEN_STATUSES]
    return {
        "run_id": str(run.id),
        "status": run.status.value,
        "pending_approval": run.status == RunStatus.AWAITING_APPROVAL,
        "findings": [_finding_view(item) for item in open_findings],
        "revisions_preview": [
            preview for item in open_findings if (preview := _preview_view(item)) is not None
        ],
        "replacement_proposals": await _replacement_proposals(session, run),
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
    return [
        await record_event(
            session,
            run,
            "status",
            message=message,
            payload={"status": status.value},
        )
    ]


def _audit(
    session: AsyncSession,
    run: Run,
    project: Project,
    actor: User,
    accepted: int,
    edited: int,
    rejected: int,
    *,
    auto: bool = False,
) -> None:
    metadata: dict[str, Any] = {
        "accepted": accepted,
        "edited": edited,
        "rejected": rejected,
    }
    if auto:
        metadata["auto"] = True
    record_audit(
        session,
        project_id=project.id,
        action=DECIDED_AUDIT_ACTION,
        target_type="run",
        target_id=run.id,
        actor_id=actor.id,
        run_id=run.id,
        metadata=metadata,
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
        action=SKIP_AUDIT_ACTION,
        target_type="run",
        target_id=run.id,
        actor_id=actor.id,
        run_id=run.id,
        metadata={"run_id": str(run.id)},
        now=datetime.now(UTC),
    )


async def decide_final_approval(
    session: AsyncSession,
    run: Run,
    project: Project,
    actor: User,
    decisions: list[dict[str, Any]],
    *,
    retention_days: int = DEFAULT_DATA_RETENTION_DAYS,
) -> DecisionResult:
    """Terapkan seluruh keputusan Persetujuan Final dalam satu transaksi.

    Pemanggil wajib ``commit`` dan menyiarkan ``events`` setelahnya. Bila
    keputusan tidak lengkap, tidak sah, atau sudah diputuskan dengan nilai
    berbeda, galat API dilempar tanpa mengubah apa pun.
    """
    if project.owner_id != actor.id:
        raise ApiError(
            403,
            "FORBIDDEN",
            "Hanya peneliti pemilik proyek yang boleh memutuskan Persetujuan Final.",
        )

    # Kunci baris run supaya dua kiriman bersamaan tidak menulis keputusan ganda.
    run = await lock_run(session, run.id)
    findings = await _load_findings(session, run.id)
    finding_by_id = {finding.id: finding for finding in findings}
    incoming = _index_decisions(decisions)
    existing = await _load_approvals(session, run.id)
    existing_by_target: dict[UUID, Approval] = {
        item.target_id: item for item in existing if item.target_id is not None
    }

    if run.status != RunStatus.AWAITING_APPROVAL:
        return _already_resolved(run, existing, incoming)

    if not findings:
        if incoming:
            raise ApiError(
                400,
                "VALIDATION_ERROR",
                "Ada finding_id yang bukan milik pemeriksaan ini.",
                details={"unknown_finding_ids": [str(item) for item in incoming]},
            )
        extend_retention(project, datetime.now(UTC), retention_days)
        _skip_without_findings(session, run, project, actor)
        run.status = RunStatus.RUNNING
        events = await _record_status(
            session,
            run,
            RunStatus.RUNNING,
            "Tidak ada temuan; Persetujuan Final dilewati.",
        )
        plan_event = await _record_approval_plan(session, run, datetime.now(UTC))
        if plan_event is not None:
            events.append(plan_event)
        return DecisionResult(str(run.id), run.status.value, False, tuple(events))

    open_findings = [item for item in findings if item.status in OPEN_STATUSES]
    missing = [str(item.id) for item in open_findings if item.id not in incoming]
    if missing:
        raise ApiError(
            409,
            "INCOMPLETE_APPROVAL",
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
                    gate=FINAL_APPROVAL_GATE,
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
    run.status = RunStatus.RUNNING
    message = (
        "Keputusan Persetujuan Final diterima; menyiapkan revisi."
        if executable
        else "Keputusan Persetujuan Final diterima; menyiapkan paket final."
    )
    events = await _record_status(session, run, RunStatus.RUNNING, message)
    plan_event = await _record_approval_plan(session, run, now)
    if plan_event is not None:
        events.append(plan_event)
    return DecisionResult(str(run.id), run.status.value, executable, tuple(events))


def _approval_satisfies(finding: Finding, approval: Approval | None) -> bool:
    if approval is None:
        return False
    if finding.status == FindingStatus.ACCEPTED:
        return approval.decision == ApprovalDecision.ACCEPT
    if finding.status == FindingStatus.EDITED:
        return approval.decision == ApprovalDecision.EDIT and approval.edited_payload is not None
    if finding.status == FindingStatus.REJECTED:
        return approval.decision == ApprovalDecision.REJECT
    return False


def _auto_decision(finding: Finding) -> tuple[ApprovalDecision, FindingStatus]:
    if finding.status == FindingStatus.REJECTED:
        return ApprovalDecision.REJECT, FindingStatus.REJECTED
    return ApprovalDecision.ACCEPT, FindingStatus.ACCEPTED


async def auto_resolve_final_approval(
    session: AsyncSession,
    run: Run,
    project: Project,
    owner: User,
    *,
    retention_days: int = DEFAULT_DATA_RETENTION_DAYS,
) -> DecisionResult:
    """Putuskan seluruh temuan tanpa menunggu tindakan manusia.

    Pemanggil wajib ``commit`` dan menyiarkan ``events``. Fungsi ini idempoten:
    temuan dan approval yang sudah sah tidak ditulis ulang.
    """
    run = await lock_run(session, run.id)
    findings = await _load_findings(session, run.id)
    existing = await _load_approvals(session, run.id)
    existing_by_target = {item.target_id: item for item in existing if item.target_id is not None}
    now = datetime.now(UTC)
    if not findings:
        if await has_skipped_audit(session, run.id):
            return DecisionResult(str(run.id), run.status.value, False, ())
        extend_retention(project, now, retention_days)
        _skip_without_findings(session, run, project, owner)
        run.status = RunStatus.RUNNING
        event = await record_event(
            session,
            run,
            "tool_result",
            tool_name=PLAN_ACTION,
            message=AUTO_SKIPPED_MESSAGE,
            payload={"status": "done", "auto": True},
            now=now,
        )
        events: list[EventView] = [event]
        plan_event = await _record_approval_plan(session, run, now)
        if plan_event is not None:
            events.append(plan_event)
        return DecisionResult(str(run.id), run.status.value, False, tuple(events))

    counts = {"accept": 0, "edit": 0, "reject": 0}
    changed = False
    for finding in findings:
        approval = existing_by_target.get(finding.id)
        if _approval_satisfies(finding, approval):
            continue
        changed = True
        decision, status = _auto_decision(finding)
        if approval is None:
            session.add(
                Approval(
                    project_id=project.id,
                    run_id=run.id,
                    gate=FINAL_APPROVAL_GATE,
                    actor_id=owner.id,
                    actor_role=owner.role,
                    target_type=ApprovalTarget.FINDING,
                    target_id=finding.id,
                    decision=decision,
                    note=AUTO_NOTE,
                    edited_payload=None,
                    created_at=now,
                )
            )
        else:
            approval.actor_id = owner.id
            approval.actor_role = owner.role
            approval.decision = decision
            approval.note = AUTO_NOTE
            approval.edited_payload = None
        finding.status = status
        finding.updated_at = now
        counts[decision.value] += 1

    if not changed:
        return DecisionResult(str(run.id), run.status.value, False, ())

    extend_retention(project, now, retention_days)
    _audit(
        session,
        run,
        project,
        owner,
        accepted=counts["accept"],
        edited=counts["edit"],
        rejected=counts["reject"],
        auto=True,
    )
    run.status = RunStatus.RUNNING
    event = await record_event(
        session,
        run,
        "tool_result",
        tool_name=PLAN_ACTION,
        message=AUTO_DECIDED_MESSAGE,
        payload={"status": "done", "auto": True, **counts},
        now=now,
    )
    events: list[EventView] = [event]
    plan_event = await _record_approval_plan(session, run, now)
    if plan_event is not None:
        events.append(plan_event)
    return DecisionResult(str(run.id), run.status.value, True, tuple(events))


def _already_resolved(
    run: Run,
    existing: list[Approval],
    incoming: dict[UUID, dict[str, Any]],
) -> DecisionResult:
    """Tangani pengiriman ulang keputusan setelah status run tidak lagi menunggu."""
    if not existing:
        raise ApiError(
            409,
            "APPROVAL_NOT_PENDING",
            "Persetujuan Final tidak sedang menunggu keputusan.",
        )
    stored = {item.target_id: item for item in existing if item.target_id is not None}
    if set(incoming) != set(stored):
        raise ApiError(
            409,
            "ALREADY_DECIDED",
            "Keputusan Persetujuan Final sudah tersimpan; perubahan memerlukan pemeriksaan baru.",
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


def _mark_approval_done(plan: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
    if not plan:
        return plan
    updated: list[dict[str, Any]] = []
    for step in plan:
        if step.get("action") == PLAN_ACTION and step.get("status") in ("pending", "running"):
            updated.append({**step, "status": "done"})
        else:
            updated.append(step)
    return updated


async def _record_approval_plan(
    session: AsyncSession,
    run: Run,
    now: datetime,
) -> EventView | None:
    """Catat event ``plan`` bila langkah Persetujuan Final berubah menjadi selesai."""
    updated = _mark_approval_done(run.plan)
    if updated == run.plan:
        return None
    run.plan = updated
    return await record_event(
        session,
        run,
        "plan",
        message="Rencana kerja diperbarui.",
        payload={"plan": updated},
        now=now,
    )
