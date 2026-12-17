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

from app.db.models import Document, Finding, FindingStatus, Revision, Run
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


async def _revisions_by_run(
    session: AsyncSession,
    project_id: uuid.UUID,
    run_ids: list[uuid.UUID],
) -> dict[uuid.UUID, Revision]:
    """Revisi terakhir per run untuk metadata versi keluaran."""
    if not run_ids:
        return {}
    revisions = await session.scalars(
        sa.select(Revision)
        .where(Revision.project_id == project_id, Revision.run_id.in_(run_ids))
        .order_by(Revision.created_at, Revision.id)
    )
    latest: dict[uuid.UUID, Revision] = {}
    for revision in revisions:
        latest[revision.run_id] = revision
    return latest


async def _documents_by_id(
    session: AsyncSession,
    document_ids: set[uuid.UUID],
) -> dict[uuid.UUID, Document]:
    """Ambil dokumen metadata yang dibutuhkan linimasa dalam satu kueri."""
    if not document_ids:
        return {}
    rows = await session.scalars(sa.select(Document).where(Document.id.in_(document_ids)))
    return {row.id: row for row in rows}


def _document_format(document: Document | None) -> str | None:
    """Format berkas dari MIME dokumen; nilai lain diperlakukan sebagai DOCX."""
    if document is None:
        return None
    return "pdf" if document.mime_type == "application/pdf" else "docx"


def _timeline_item(
    run: Run,
    codes: set[str],
    fixed_codes: set[str],
    revision: Revision | None,
    base_document: Document | None,
    output_document: Document | None,
) -> dict[str, Any]:
    """Satu baris linimasa versi dengan label dan relasi dokumen otoritatif."""
    effective_document = output_document or base_document
    return {
        "id": str(run.id),
        "status": run.status.value,
        "created_at": to_iso_z(run.created_at),
        "penggugur_open": run.penggugur_open,
        "catatan_open": run.catatan_open,
        "finding_count": run.penggugur_open + run.catatan_open,
        "readiness_score": run.readiness_score,
        "revision_id": str(revision.id) if revision is not None else None,
        "version_label": effective_document.version_label if effective_document else None,
        "document_format": _document_format(effective_document),
        "filename": effective_document.original_filename if effective_document else None,
        "base_document_id": str(run.base_document_id) if run.base_document_id else None,
        "output_document_id": (
            str(revision.output_document_id)
            if revision is not None and revision.output_document_id
            else None
        ),
        "is_final": bool(revision is not None and run.status.value == "completed"),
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
    revisions = await _revisions_by_run(session, project_id, run_ids)
    document_ids = {run.base_document_id for run in runs if run.base_document_id is not None}
    document_ids.update(revision.output_document_id for revision in revisions.values())
    documents = await _documents_by_id(session, document_ids)

    ascending: list[dict[str, Any]] = []
    previous_codes: set[str] = set()
    for run in runs:
        codes = codes_by_run[run.id]
        revision = revisions.get(run.id)
        base_document = documents.get(run.base_document_id) if run.base_document_id else None
        output_document = (
            documents.get(revision.output_document_id)
            if revision is not None and revision.output_document_id
            else None
        )
        ascending.append(
            _timeline_item(
                run,
                codes,
                previous_codes - codes,
                revision,
                base_document,
                output_document,
            )
        )
        previous_codes = codes

    descending = list(reversed(ascending))
    total = len(descending)
    page = descending[offset : offset + limit]
    return page, total
