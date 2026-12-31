"""Pembentuk respons proyek dan run untuk panel pelacakan.

Hitung mundur memakai zona waktu Asia/Jakarta (WIB) di backend sesuai kontrak.
Nilai yang belum ada (misalnya temuan) dilaporkan nol atau null, bukan dikarang.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Document,
    DocumentKind,
    Finding,
    FindingStatus,
    Project,
    Run,
    RunStatus,
    Severity,
)
from app.services.reference_store import ReferenceCounts, counts_for_project, summary_payload

WIB = timezone(timedelta(hours=7), name="WIB")
SECONDS_PER_DAY = 86_400
MONTHS = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
)


def as_utc(value: datetime) -> datetime:
    """Anggap waktu tanpa zona sebagai UTC, lalu konversi ke UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def to_iso_z(value: datetime | None) -> str | None:
    """Format waktu opsional sebagai ISO-8601 UTC berakhiran ``Z``."""
    if value is None:
        return None
    return as_utc(value).isoformat().replace("+00:00", "Z")


def days_remaining_wib(deadline_at: datetime | None, now: datetime) -> int | None:
    """Sisa hari dibulatkan ke atas setelah tenggat dikonversi ke WIB."""
    if deadline_at is None:
        return None
    deadline = as_utc(deadline_at)
    current = as_utc(now)
    remaining = (deadline - current).total_seconds()
    return math.ceil(remaining / SECONDS_PER_DAY)


def deadline_label(deadline_at: datetime | None) -> str | None:
    """Label tenggat berbahasa Indonesia dalam WIB."""
    if deadline_at is None:
        return None
    local = as_utc(deadline_at).astimezone(WIB)
    month = MONTHS[local.month - 1]
    return f"{local.day:02d} {month} {local.year}, {local.hour:02d}.{local.minute:02d} WIB"


def run_payload(run: Run) -> dict[str, Any]:
    """Bentuk objek run sesuai tipe ``Run`` di frontend."""
    error = None
    if run.error_code:
        error = {
            "code": run.error_code,
            "message": run.error_message or "Pemeriksaan gagal.",
            "retryable": False,
        }

    return {
        "id": str(run.id),
        "project_id": str(run.project_id),
        "status": run.status.value,
        "goal": run.goal,
        "plan": run.plan,
        "penggugur_open": run.penggugur_open,
        "catatan_open": run.catatan_open,
        "readiness_score": run.readiness_score,
        "error": error,
        "started_at": to_iso_z(run.started_at),
        "finished_at": to_iso_z(run.finished_at),
    }


async def latest_run(session: AsyncSession, project_id: Any) -> Run | None:
    """Run terbaru proyek, dipakai untuk ringkasan dan ``latest_run_id``."""
    return await session.scalar(
        sa.select(Run)
        .where(Run.project_id == project_id)
        .order_by(Run.created_at.desc(), Run.id.desc())
        .limit(1)
    )


def document_summary(document: Document) -> dict[str, Any]:
    """Ringkasan dokumen untuk ``GET /projects/{id}`` dan daftar dokumen."""
    return {
        "id": str(document.id),
        "kind": document.kind.value,
        "version_label": document.version_label,
        "original_filename": document.original_filename,
        "size_bytes": document.size_bytes,
        "page_count": document.page_count,
        "note": document.note,
        "created_at": to_iso_z(document.created_at),
    }


async def latest_draft_documents(
    session: AsyncSession,
    project_ids: list[Any],
) -> dict[Any, Document]:
    """Draf terbaru tiap proyek dalam satu kueri untuk daftar Beranda."""
    if not project_ids:
        return {}
    statement = (
        sa.select(Document)
        .where(
            Document.project_id.in_(list(project_ids)),
            Document.kind == DocumentKind.DRAFT,
        )
        .order_by(Document.project_id, Document.created_at.desc(), Document.id.desc())
    )
    latest: dict[Any, Document] = {}
    for document in await session.scalars(statement):
        latest.setdefault(document.project_id, document)
    return latest


def document_badge_payload(document: Document | None) -> dict[str, Any] | None:
    """Badge versi dokumen draf; estimasi hanya untuk PDF."""
    if document is None:
        return None
    filename = document.original_filename.lower()
    is_pdf = document.mime_type == "application/pdf" or filename.endswith(".pdf")
    return {
        "version_label": document.version_label or "v1",
        "format": "pdf" if is_pdf else "docx",
        "estimated": is_pdf,
    }


async def finding_summaries_by_run(
    session: AsyncSession,
    run_ids: list[Any],
) -> dict[Any, str]:
    """Temuan penggugur pertama yang masih perlu diperbaiki per run."""
    if not run_ids:
        return {}
    statement = (
        sa.select(Finding.run_id, Finding.title)
        .where(
            Finding.run_id.in_(list(run_ids)),
            Finding.severity == Severity.PENGGUGUR,
            Finding.status.in_((FindingStatus.OPEN, FindingStatus.ACCEPTED, FindingStatus.EDITED)),
        )
        .order_by(Finding.run_id, Finding.created_at, Finding.id)
    )
    summaries: dict[Any, str] = {}
    for run_id, title in await session.execute(statement):
        summaries.setdefault(run_id, title)
    return summaries


async def list_project_documents(
    session: AsyncSession,
    project_id: Any,
) -> list[Document]:
    """Semua dokumen proyek, terbaru lebih dulu."""
    return list(
        await session.scalars(
            sa.select(Document)
            .where(Document.project_id == project_id)
            .order_by(Document.created_at.desc(), Document.id.desc())
        )
    )


async def build_project_payload(
    session: AsyncSession,
    project: Project,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Bentuk ``ProjectDetail`` termasuk ringkasan dokumen proyek."""
    current = now or datetime.now(UTC)
    run = await latest_run(session, project.id)

    payload = project_summary(project, run, now=current)
    counts = await counts_for_project(session, project.id)
    payload["reference_summary"] = summary_payload(counts)
    payload["retracted_count"] = counts.problem
    documents = await list_project_documents(session, project.id)
    payload.update(
        {
            "data_consent_at": to_iso_z(project.data_consent_at),
            "retention_expires_at": to_iso_z(project.retention_expires_at),
            "documents": [document_summary(item) for item in documents],
        }
    )
    return payload


def project_summary(
    project: Project,
    run: Run | None,
    *,
    counts: ReferenceCounts | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Ringkasan proyek untuk satu baris daftar Beranda."""
    current = now or datetime.now(UTC)
    days = days_remaining_wib(project.deadline_at, current)
    return {
        "id": str(project.id),
        "title": project.title,
        "scheme_code": project.scheme_code,
        "scheme_name": project.scheme_name,
        "institution": project.institution,
        "proposal_type": project.proposal_type.value,
        "goal": project.goal,
        "status": project.status.value,
        "deadline_at": to_iso_z(project.deadline_at),
        "deadline_label": deadline_label(project.deadline_at),
        "days_remaining_wib": days,
        "deadline_state": deadline_state(days),
        "penggugur_open": run.penggugur_open if run else 0,
        "catatan_open": run.catatan_open if run else 0,
        "readiness_score": run.readiness_score if run else None,
        "latest_run_id": str(run.id) if run else None,
        "created_at": to_iso_z(project.created_at),
        "updated_at": to_iso_z(project.updated_at),
        "awaiting_approval": run.status == RunStatus.AWAITING_APPROVAL if run else False,
        "reference_summary": summary_payload(counts),
        "retracted_count": counts.problem if counts else 0,
    }


def deadline_state(days_remaining_wib: int | None) -> str | None:
    """Status tenggat berdasarkan sisa hari WIB.

    - on_track: > 7 hari
    - close: 1-7 hari
    - overdue: <= 0 hari
    """
    if days_remaining_wib is None:
        return None
    if days_remaining_wib > 7:
        return "on_track"
    if days_remaining_wib >= 1:
        return "close"
    return "overdue"


def readiness_score(penggugur_open: int, catatan_open: int) -> int:
    """Rumus skor kesiapan kontrak §9.1, dijepit 0 sampai 100."""
    raw = 100 - (20 * penggugur_open) - (5 * catatan_open)
    return max(0, min(100, raw))
