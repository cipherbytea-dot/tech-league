"""Node triase dan skor kesiapan untuk graf LangGraph.

Memisahkan temuan penggugur/catatan dan menghitung readiness_score
sesuai kontrak KONTRAK_API.md §9.1.
"""

from __future__ import annotations

from dataclasses import replace
from uuid import UUID

from sqlalchemy import select, update

from app.agent.state import AgentState, FindingDraft
from app.db.models import Project, ProjectStatus, Run
from app.services.version_memory import mark_fixed_findings

READINESS_WEIGHT_PENGGUGUR = 20
READINESS_WEIGHT_CATATAN = 5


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
