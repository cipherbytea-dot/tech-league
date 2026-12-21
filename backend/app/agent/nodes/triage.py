"""Node triase dan skor kesiapan untuk graf LangGraph.

Memisahkan temuan penggugur/catatan dan menghitung readiness_score
sesuai kontrak KONTRAK_API.md §9.1.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.state import AgentState, Evidence, FindingDraft, Proposal
from app.db.models import Finding, Project, ProjectStatus, Run, RunStatus
from app.services.run_events import record_event
from app.services.version_memory import mark_fixed_findings

READINESS_WEIGHT_PENGGUGUR = 20
READINESS_WEIGHT_CATATAN = 5
FINAL_APPROVAL_ACTION = "final_approval"


def _count_open(findings: list[FindingDraft], severity: str) -> int:
    """Hitung temuan dengan severity tertentu yang belum fixed.

    Status fixed: "fixed" (sudah diperbaiki via revisi).
    Status open: "open", "accepted", "edited", "rejected" (masih dihitung).

    Catatan: FindingDraft di state agen belum punya status (status ada di DB).
    Semua findings di state dianggap open karena Persetujuan Final belum dieksekusi.
    """
    return sum(1 for f in findings if f.severity == severity)


async def _persist_scores(
    session_factory,
    run_id: UUID,
    penggugur_open: int,
    catatan_open: int,
    readiness_score: int,
    current_codes: set[str],
) -> None:
    """Simpan skor ke tabel runs dan rekam temuan yang hilang antarversi."""
    async with session_factory() as session:
        await session.execute(
            update(Run)
            .where(Run.id == run_id)
            .values(
                penggugur_open=penggugur_open,
                catatan_open=catatan_open,
                readiness_score=readiness_score,
            )
        )
        if penggugur_open + catatan_open > 0:
            project_id = await session.scalar(select(Run.project_id).where(Run.id == run_id))
            if project_id is not None:
                await session.execute(
                    update(Project)
                    .where(Project.id == project_id, Project.status == ProjectStatus.CHECKING)
                    .values(status=ProjectStatus.NEEDS_REVISION)
                )
        await mark_fixed_findings(session, run_id, current_codes)
        await session.commit()


def triage_and_score(state: AgentState) -> AgentState:
    """Node triase: hitung penggugur_open, catatan_open, readiness_score.

    Rumus kontrak §9.1:
    readiness_score = clamp(0, 100, 100 - 20*penggugur_open - 5*catatan_open)
    """
    # Di state agen, semua findings dianggap "open" (belum ada keputusan Persetujuan Final)
    penggugur_open = _count_open(state.findings, "penggugur")
    catatan_open = _count_open(state.findings, "catatan")

    raw = (
        100
        - (READINESS_WEIGHT_PENGGUGUR * penggugur_open)
        - (READINESS_WEIGHT_CATATAN * catatan_open)
    )
    _ = max(0, min(100, raw))

    # Update state untuk UI pelacakan: tandai langkah triase selesai
    updated_plan = [
        replace(step, status="done" if step.action == "triage_and_score" else step.status)
        for step in state.plan
    ]

    # Skor disimpan ke state opsional (misalnya via metadata) untuk finalize_audit
    return replace(state, plan=updated_plan)


# Fungsi helper untuk dipanggil dari finalize_audit atau run hook
async def persist_triage_scores(
    run_id: UUID,
    findings: list[FindingDraft],
    session_factory,
) -> tuple[int, int, int]:
    """Hitung dan simpan skor triase ke tabel runs.

    Returns: (penggugur_open, catatan_open, readiness_score)
    """
    penggugur_open = _count_open(findings, "penggugur")
    catatan_open = _count_open(findings, "catatan")
    raw = (
        100
        - (READINESS_WEIGHT_PENGGUGUR * penggugur_open)
        - (READINESS_WEIGHT_CATATAN * catatan_open)
    )
    readiness_score = max(0, min(100, raw))

    await _persist_scores(
        session_factory,
        run_id,
        penggugur_open,
        catatan_open,
        readiness_score,
        {finding.code for finding in findings},
    )
    return penggugur_open, catatan_open, readiness_score


def _finalize_plan(plan: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
    """Tutup rencana tanpa menghapus pekerjaan yang sudah tercatat.

    Langkah ``done``/``skipped`` yang sudah ditetapkan node sebelumnya dipertahankan
    agar alat yang benar-benar dijalankan tidak tampak "Dilewati". Hanya langkah
    Persetujuan Final yang dipaksa ``running``; langkah ``pending`` yang tersisa
    (seharusnya tidak ada) ditutup sebagai ``skipped``.
    """
    if not plan:
        return plan
    updated: list[dict[str, Any]] = []
    for step in plan:
        action = step.get("action")
        status = step.get("status")
        if action == FINAL_APPROVAL_ACTION:
            updated.append({**step, "status": "running"})
        elif status in ("done", "skipped"):
            updated.append(step)
        else:
            updated.append({**step, "status": "skipped"})
    return updated


def _proposal(value: Any) -> Proposal | None:
    """Ubah proposal JSON dari baris temuan menjadi ``Proposal`` state."""
    if not isinstance(value, dict):
        return None
    action = value.get("action")
    if not isinstance(action, str) or not action:
        return None
    params = value.get("params") if isinstance(value.get("params"), dict) else {}
    return Proposal(action=action, params=dict(params))


def to_finding_draft(finding: Finding) -> FindingDraft:
    """Petakan baris ``Finding`` menjadi ``FindingDraft`` untuk triase."""
    evidence = finding.evidence if isinstance(finding.evidence, dict) else {}
    raw_locator = evidence.get("draft_locator")
    locator = raw_locator if isinstance(raw_locator, dict) else None
    guide_page = evidence.get("guide_page")
    draft_page = evidence.get("draft_page")
    excerpt = evidence.get("excerpt")
    return FindingDraft(
        code=finding.code,
        title=finding.title,
        description=finding.description,
        severity=finding.severity.value,
        confidence=finding.confidence.value,
        evidence=Evidence(
            guide_page=int(guide_page) if isinstance(guide_page, int) else None,
            draft_page=int(draft_page) if isinstance(draft_page, int) else None,
            draft_locator=locator,
            excerpt=excerpt if isinstance(excerpt, str) else "",
        ),
        proposal=_proposal(finding.proposal),
    )


async def triage_run(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: UUID,
) -> tuple[int, int, int, int]:
    """Triase temuan run, simpan skor, lalu pindah run ke ``awaiting_approval``.

    Mengembalikan ``(jumlah_temuan, penggugur_open, catatan_open, readiness_score)``.
    """
    async with session_factory() as session:
        rows = list(
            await session.scalars(
                select(Finding)
                .where(Finding.run_id == run_id)
                .order_by(Finding.created_at, Finding.id)
            )
        )
    drafts = [to_finding_draft(item) for item in rows]
    penggugur_open, catatan_open, readiness_score = await persist_triage_scores(
        run_id, drafts, session_factory
    )
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        run.status = RunStatus.AWAITING_APPROVAL
        run.plan = _finalize_plan(run.plan)
        await record_event(
            session,
            run,
            "plan",
            message="Rencana kerja diperbarui.",
            payload={"plan": run.plan},
        )
        await record_event(
            session,
            run,
            "status",
            message="Pemeriksaan selesai; menunggu Persetujuan Final.",
            payload={"status": RunStatus.AWAITING_APPROVAL.value},
        )
        await record_event(
            session,
            run,
            "gate",
            message="Persetujuan Final menunggu keputusan.",
            payload={"gate": 1},
        )
        await session.commit()
    return len(drafts), penggugur_open, catatan_open, readiness_score


__all__ = [
    "READINESS_WEIGHT_CATATAN",
    "READINESS_WEIGHT_PENGGUGUR",
    "persist_triage_scores",
    "to_finding_draft",
    "triage_and_score",
    "triage_run",
]
