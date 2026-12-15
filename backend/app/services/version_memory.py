"""Memori antarversi: rekam temuan yang hilang saat draf naik versi.

Progres antarversi dihitung dari ``findings.code``: kode yang sama dianggap isu
yang sama (kontrak ``docs/KONTRAK_API.md`` §5.11). Saat run baru selesai,
temuan run sebelumnya yang kodenya tidak muncul lagi ditandai ``fixed``.
Seluruh fungsi di sini murni terhadap basis data: tanpa jaringan, tanpa model AI.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Finding, FindingStatus, Revision, Run
from app.services.run_view import to_iso_z

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


async def finding_codes(session: AsyncSession, run_id: uuid.UUID) -> set[str]:
    """Kumpulan kode temuan pada satu run."""
    rows = await session.scalars(sa.select(Finding.code).where(Finding.run_id == run_id))
    return {code for code in rows if code}


async def previous_run(session: AsyncSession, run: Run) -> Run | None:
    """Run tepat sebelum ``run`` pada proyek yang sama, urut ``created_at`` lalu ``id``."""
    statement = (
        sa.select(Run)
        .where(
            Run.project_id == run.project_id,
            sa.or_(
                Run.created_at < run.created_at,
                sa.and_(Run.created_at == run.created_at, Run.id < run.id),
            ),
        )
        .order_by(Run.created_at.desc(), Run.id.desc())
        .limit(1)
    )
    return await session.scalar(statement)


async def mark_fixed_findings(
    session: AsyncSession,
    run_id: uuid.UUID,
    current_codes: set[str],
    *,
    now: datetime | None = None,
) -> list[str]:
    """Tandai temuan run sebelumnya yang kodenya hilang di run ini sebagai ``fixed``.

    ``current_codes`` berasal dari hasil triase run berjalan. Temuan yang sudah
    ``fixed`` tidak disentuh agar pemanggilan ulang idempoten. Mengembalikan
    daftar kode yang baru ditandai ``fixed``, terurut dan tanpa duplikat.
    """
    current = await session.get(Run, run_id)
    if current is None:
        return []
    previous = await previous_run(session, current)
    if previous is None:
        return []

    moment = now or datetime.now(UTC)
    findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == previous.id)))
    marked: set[str] = set()
    for finding in findings:
        if finding.code in current_codes or finding.status == FindingStatus.FIXED:
            continue
        finding.status = FindingStatus.FIXED
        finding.updated_at = moment
        marked.add(finding.code)
    await session.flush()
    return sorted(marked)


async def _codes_by_run(
    session: AsyncSession,
    run_ids: list[uuid.UUID],
) -> dict[uuid.UUID, set[str]]:
    """Kode temuan untuk banyak run dalam satu kueri."""
    codes: dict[uuid.UUID, set[str]] = {run_id: set() for run_id in run_ids}
    if not run_ids:
        return codes
    rows = await session.execute(
        sa.select(Finding.run_id, Finding.code).where(Finding.run_id.in_(run_ids))
    )
    for run_id, code in rows:
        if code:
            codes[run_id].add(code)
    return codes


async def _revision_by_run(
    session: AsyncSession,
    project_id: uuid.UUID,
    run_ids: list[uuid.UUID],
) -> dict[uuid.UUID, uuid.UUID]:
    """Revisi terakhir per run untuk medan ``revision_id``."""
    if not run_ids:
        return {}
    revisions = await session.scalars(
        sa.select(Revision)
        .where(Revision.project_id == project_id, Revision.run_id.in_(run_ids))
        .order_by(Revision.created_at)
    )
    latest: dict[uuid.UUID, uuid.UUID] = {}
    for revision in revisions:
        latest[revision.run_id] = revision.id
    return latest


def _timeline_item(
    run: Run,
    codes: set[str],
    fixed_codes: set[str],
    revision_id: uuid.UUID | None,
) -> dict[str, Any]:
    """Satu baris linimasa versi sesuai kontrak §5.11 plus medan aditif kode."""
    return {
        "id": str(run.id),
        "status": run.status.value,
        "created_at": to_iso_z(run.created_at),
        "penggugur_open": run.penggugur_open,
        "catatan_open": run.catatan_open,
        "readiness_score": run.readiness_score,
        "revision_id": str(revision_id) if revision_id is not None else None,
        "finding_codes": sorted(codes),
        "fixed_codes": sorted(fixed_codes),
    }


async def build_timeline(
    session: AsyncSession,
    project_id: uuid.UUID,
    *,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    """Linimasa run proyek, terbaru lebih dulu, dengan kode yang sudah hilang.

    ``fixed_codes`` sebuah run berisi kode run sebelumnya yang tidak muncul lagi
    di run itu. Jumlah temuan per run tetap dari ``penggugur_open`` dan
    ``catatan_open``. Urutan keluaran mengikuti §1.5 (``created_at`` menurun).
    """
    runs = list(
        await session.scalars(
            sa.select(Run).where(Run.project_id == project_id).order_by(Run.created_at, Run.id)
        )
    )
    run_ids = [run.id for run in runs]
    codes_by_run = await _codes_by_run(session, run_ids)
    revisions = await _revision_by_run(session, project_id, run_ids)

    ascending: list[dict[str, Any]] = []
    previous_codes: set[str] = set()
    for run in runs:
        codes = codes_by_run[run.id]
        ascending.append(_timeline_item(run, codes, previous_codes - codes, revisions.get(run.id)))
        previous_codes = codes

    descending = list(reversed(ascending))
    total = len(descending)
    page = descending[offset : offset + limit]
    return page, total
