"""Endpoint temuan: daftar per run dan temuan tunggal (kontrak §5.7)."""

from __future__ import annotations

import uuid
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import (
    Confidence,
    Finding,
    FindingStatus,
    Project,
    Run,
    Severity,
)
from app.services.run_view import to_iso_z

router = APIRouter(tags=["findings"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


def finding_payload(finding: Finding, *, include_excerpt: bool = True) -> dict[str, Any]:
    """Bentuk respons temuan sesuai kontrak §5.7."""
    evidence = finding.evidence if isinstance(finding.evidence, dict) else {}
    payload_evidence: dict[str, Any] = {
        "guide_page": evidence.get("guide_page"),
        "draft_page": evidence.get("draft_page"),
        "draft_locator": evidence.get("draft_locator"),
    }
    if include_excerpt:
        payload_evidence["excerpt"] = evidence.get("excerpt")
    return {
        "id": str(finding.id),
        "code": finding.code,
        "title": finding.title,
        "description": finding.description,
        "severity": finding.severity.value,
        "confidence": finding.confidence.value,
        "evidence": payload_evidence,
        "status": finding.status.value,
        "proposal": finding.proposal,
        "created_at": to_iso_z(finding.created_at),
    }


async def _load_run_access(
    session: SessionDep,
    run_id: uuid.UUID,
    user: CurrentUser,
) -> Run:
    run = await session.get(Run, run_id)
    if run is None:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    project = await session.get(Project, run.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    return run


@router.get("/runs/{run_id}/findings")
async def list_run_findings(
    run_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    severity: Severity | None = None,
    status: FindingStatus | None = None,
    confidence: Confidence | None = None,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar temuan satu run: penggugur lebih dulu, lalu urut waktu."""
    await _load_run_access(session, run_id, user)

    filters: list[Any] = [Finding.run_id == run_id]
    if severity is not None:
        filters.append(Finding.severity == severity)
    if status is not None:
        filters.append(Finding.status == status)
    if confidence is not None:
        filters.append(Finding.confidence == confidence)

    total = await session.scalar(sa.select(sa.func.count()).select_from(Finding).where(*filters))
    rows = await session.scalars(
        sa.select(Finding)
        .where(*filters)
        .order_by(
            sa.case((Finding.severity == Severity.PENGGUGUR, 0), else_=1),
            Finding.created_at,
            Finding.id,
        )
        .offset(offset)
        .limit(limit)
    )
    return {
        "items": [finding_payload(row) for row in rows],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


@router.get("/findings/{finding_id}")
async def get_finding(
    finding_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Objek temuan tunggal; hanya pemilik proyek terkait."""
    finding = await session.get(Finding, finding_id)
    if finding is None:
        raise ApiError(404, "NOT_FOUND", "Temuan tidak ditemukan.")
    run = await session.get(Run, finding.run_id)
    if run is None:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    project = await session.get(Project, run.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    return finding_payload(finding)
