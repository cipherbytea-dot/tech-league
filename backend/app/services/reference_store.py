"""Penyimpanan hasil verifikasi referensi dan bentuk respons API.

Baris referensi memakai kunci dedupe kontrak: ``(project_id, doi)`` bila DOI
ada, selain itu ``(project_id, raw_hash)``. Verifikasi ulang memakai baris yang
sama dan menambah percobaan baru, bukan membuat duplikat.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Reference,
    ReferenceStatus,
    VerificationAttempt,
)
from app.services.crossref import normalize_doi
from app.services.reference_verification import (
    ReferenceQuery,
    VerificationOutcome,
    raw_text_hash,
)

STATUS_LABELS = {
    ReferenceStatus.VERIFIED: "Terverifikasi",
    ReferenceStatus.REVIEW: "Perlu Ditinjau",
    ReferenceStatus.PROBLEM: "Ditarik oleh penerbit",
}


@dataclass(frozen=True)
class ReferenceCounts:
    """Jumlah referensi per status untuk satu proyek."""

    verified: int = 0
    review: int = 0
    problem: int = 0

    @property
    def total(self) -> int:
        return self.verified + self.review + self.problem


async def save_outcome(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    run_id: uuid.UUID | None,
    reference: ReferenceQuery,
    outcome: VerificationOutcome,
    now: datetime | None = None,
) -> Reference:
    """Simpan atau perbarui satu referensi beserta seluruh percobaannya."""
    moment = now or datetime.now(UTC)
    row = await _find_row(session, project_id, reference)
    if row is None:
        row = Reference(
            project_id=project_id,
            raw_text=reference.raw_text,
            raw_hash=raw_text_hash(reference.raw_text),
            status=ReferenceStatus.REVIEW,
        )
        session.add(row)

    _apply_query(row, reference)
    row.run_id = run_id
    row.status = outcome.status
    row.verified_via = outcome.verified_via
    row.metadata_match = outcome.metadata_match
    row.retraction_note = outcome.retraction_note
    row.checked_at = moment
    row.updated_at = moment
    await session.flush()

    for index, attempt in enumerate(outcome.attempts):
        session.add(
            VerificationAttempt(
                reference_id=row.id,
                source=attempt.source,
                query=attempt.query,
                found=attempt.found,
                http_status=attempt.http_status,
                latency_ms=attempt.latency_ms,
                response_excerpt=attempt.response_excerpt,
                error_code=attempt.error_code,
                created_at=moment + timedelta(microseconds=index),
            )
        )
    await session.flush()
    return row


async def _find_row(
    session: AsyncSession,
    project_id: uuid.UUID,
    reference: ReferenceQuery,
) -> Reference | None:
    """Cari baris lama lewat DOI, lalu lewat hash teks sebagai cadangan."""
    doi = normalize_doi(reference.doi) if reference.doi else None
    if doi:
        found = await session.scalar(
            sa.select(Reference).where(Reference.project_id == project_id, Reference.doi == doi)
        )
        if found is not None:
            return found
    digest = raw_text_hash(reference.raw_text)
    return await session.scalar(
        sa.select(Reference).where(
            Reference.project_id == project_id,
            Reference.raw_hash == digest,
        )
    )


def _apply_query(row: Reference, reference: ReferenceQuery) -> None:
    """Salin medan kueri ke baris; DOI disimpan ternormalisasi."""
    row.raw_text = reference.raw_text
    row.raw_hash = raw_text_hash(reference.raw_text)
    row.doi = normalize_doi(reference.doi) if reference.doi else None
    row.title = reference.title
    row.authors = reference.authors
    row.year = reference.year
    row.journal = reference.journal


async def counts_by_project(
    session: AsyncSession,
    project_ids: Sequence[uuid.UUID],
) -> dict[uuid.UUID, ReferenceCounts]:
    """Hitung referensi per status untuk banyak proyek dalam satu kueri."""
    if not project_ids:
        return {}
    statement = (
        sa.select(Reference.project_id, Reference.status, sa.func.count())
        .where(Reference.project_id.in_(list(project_ids)))
        .group_by(Reference.project_id, Reference.status)
    )
    totals: dict[uuid.UUID, dict[ReferenceStatus, int]] = {}
    for project_id, status, count in await session.execute(statement):
        totals.setdefault(project_id, {})[status] = int(count)
    return {
        project_id: ReferenceCounts(
            verified=values.get(ReferenceStatus.VERIFIED, 0),
            review=values.get(ReferenceStatus.REVIEW, 0),
            problem=values.get(ReferenceStatus.PROBLEM, 0),
        )
        for project_id, values in totals.items()
    }


async def counts_for_project(
    session: AsyncSession,
    project_id: uuid.UUID,
) -> ReferenceCounts:
    """Hitung referensi satu proyek."""
    totals = await counts_by_project(session, [project_id])
    return totals.get(project_id, ReferenceCounts())


def summary_payload(counts: ReferenceCounts | None) -> dict[str, Any] | None:
    """Ringkasan referensi untuk Beranda; ``None`` bila belum pernah diperiksa."""
    if counts is None or counts.total == 0:
        return None
    if counts.problem:
        status = ReferenceStatus.PROBLEM
        label = f"{counts.problem} Ditarik oleh penerbit"
        icon = "retracted"
    elif counts.review:
        status = ReferenceStatus.REVIEW
        label = f"{counts.review} Perlu Ditinjau"
        icon = "alert"
    else:
        status = ReferenceStatus.VERIFIED
        label = "Semua Terverifikasi"
        icon = None
    detail_parts = [f"{counts.verified} cocok"]
    if counts.review:
        detail_parts.append(f"{counts.review} perlu dicek")
    if counts.problem:
        detail_parts.append(f"{counts.problem} ditarik")
    payload: dict[str, Any] = {
        "status": status.value,
        "label": label,
        "detail": " · ".join(detail_parts),
    }
    if icon:
        payload["icon"] = icon
    return payload


def reference_payload(row: Reference) -> dict[str, Any]:
    """Bentuk objek ``Reference`` sesuai kontrak §5.8."""
    return {
        "id": str(row.id),
        "raw_text": row.raw_text,
        "doi": row.doi,
        "title": row.title,
        "authors": row.authors,
        "year": row.year,
        "journal": row.journal,
        "status": row.status.value,
        "verified_via": row.verified_via.value if row.verified_via else None,
        "metadata_match": row.metadata_match,
        "retraction_note": row.retraction_note,
        "replacement": row.replacement,
        "checked_at": _iso_z(row.checked_at),
    }


def attempt_payload(row: VerificationAttempt) -> dict[str, Any]:
    """Bentuk objek percobaan verifikasi sesuai kontrak §5.8."""
    return {
        "source": row.source.value,
        "query": row.query,
        "found": row.found,
        "http_status": row.http_status,
        "latency_ms": row.latency_ms,
        "error_code": row.error_code,
        "created_at": _iso_z(row.created_at),
    }


def _iso_z(value: datetime | None) -> str | None:
    """Format waktu opsional sebagai ISO-8601 UTC berakhiran ``Z``."""
    if value is None:
        return None
    moment = value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")
