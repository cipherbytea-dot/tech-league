"""Node triase dan skor kesiapan untuk graf LangGraph.

Memisahkan temuan penggugur/catatan dan menghitung readiness_score
sesuai kontrak KONTRAK_API.md §9.1.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.state import Evidence, FindingDraft, Proposal
from app.db.models import Finding, Project, ProjectStatus, Run, RunStatus
from app.services.finding_store import CITATION_UNCITED_CODE, CITATION_UNMATCHED_CODE
from app.services.run_events import record_event
from app.services.version_memory import mark_fixed_findings

READINESS_WEIGHT_PENGGUGUR = 20
READINESS_WEIGHT_CATATAN = 5
READINESS_WEIGHTS_BY_PROPOSAL_TYPE: dict[str, tuple[int, int]] = {
    "penelitian": (READINESS_WEIGHT_PENGGUGUR, READINESS_WEIGHT_CATATAN),
    "pengabdian": (READINESS_WEIGHT_PENGGUGUR, READINESS_WEIGHT_CATATAN),
    "pendidikan": (READINESS_WEIGHT_PENGGUGUR, READINESS_WEIGHT_CATATAN),
}
CITATION_FINDING_CODES = frozenset(
    {
        CITATION_UNMATCHED_CODE,
        CITATION_UNCITED_CODE,
        "CITATION_STYLE",
        "MIN_REFERENCES",
        "CITATION_TWO_WAY",
    }
)
FINAL_APPROVAL_ACTION = "final_approval"


def _count_open(findings: list[FindingDraft], severity: str) -> int:
    """Hitung temuan dengan severity tertentu yang belum fixed.

    Status fixed: "fixed" (sudah diperbaiki via revisi).
    Status open: "open", "accepted", "edited", "rejected" (masih dihitung).

    Catatan: FindingDraft di state agen belum punya status (status ada di DB).
    Semua findings di state dianggap open karena Persetujuan Final belum dieksekusi.
    """
    return sum(1 for f in findings if f.severity == severity)


def _proposal_type_value(proposal_type: object | None) -> str | None:
    """Normalkan enum atau teks jenis proposal; nilai kosong menjadi None."""
    if proposal_type is None:
        return None
    value = getattr(proposal_type, "value", proposal_type)
    return str(value).strip().casefold() or None


def _weights(proposal_type: str | None) -> tuple[int, int]:
    """Bobot skor per jenis; default kontrak 20/5 dipakai semua jenis."""
    return READINESS_WEIGHTS_BY_PROPOSAL_TYPE.get(
        proposal_type or "penelitian",
        (READINESS_WEIGHT_PENGGUGUR, READINESS_WEIGHT_CATATAN),
    )


def _scored_findings(
    findings: list[FindingDraft],
    proposal_type: str | None,
) -> list[FindingDraft]:
    """Pendidikan tidak menghitung temuan sitasi karena sitasi opsional."""
    if proposal_type != "pendidikan":
        return findings
    return [finding for finding in findings if finding.code not in CITATION_FINDING_CODES]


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


async def persist_triage_scores(
    run_id: UUID,
    findings: list[FindingDraft],
    session_factory,
    *,
    proposal_type: object | None = None,
) -> tuple[int, int, int]:
    """Hitung dan simpan skor triase ke tabel runs; sadar jenis proposal.

    Pendidikan tidak menghitung temuan sitasi karena sitasi opsional. Bobot
    default tetap 20/5 untuk ketiga jenis sesuai kontrak §9.1.
    """
    mode = _proposal_type_value(proposal_type)
    scored = _scored_findings(findings, mode)
    weight_penggugur, weight_catatan = _weights(mode)
    penggugur_open = _count_open(scored, "penggugur")
    catatan_open = _count_open(scored, "catatan")
    raw = 100 - (weight_penggugur * penggugur_open) - (weight_catatan * catatan_open)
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
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        project = await session.get(Project, run.project_id)
        proposal_type = project.proposal_type.value if project is not None else None
        rows = list(
            await session.scalars(
                select(Finding)
                .where(Finding.run_id == run_id)
                .order_by(Finding.created_at, Finding.id)
            )
        )
    drafts = [to_finding_draft(item) for item in rows]
    penggugur_open, catatan_open, readiness_score = await persist_triage_scores(
        run_id, drafts, session_factory, proposal_type=proposal_type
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
    "CITATION_FINDING_CODES",
    "READINESS_WEIGHTS_BY_PROPOSAL_TYPE",
    "READINESS_WEIGHT_CATATAN",
    "READINESS_WEIGHT_PENGGUGUR",
    "persist_triage_scores",
    "to_finding_draft",
    "triage_run",
]
