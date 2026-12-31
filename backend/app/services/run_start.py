"""Layanan mulai run yang dipakai endpoint run dan chat Ruang Kerja."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import ApiError
from app.config import Settings
from app.db.models import (
    ACTIVE_RUN_STATUSES,
    Document,
    DocumentKind,
    Project,
    ProjectStatus,
    Ruleset,
    RulesetStatus,
    Run,
    RunStatus,
    User,
)
from app.services.audit import record_audit
from app.services.run_events import record_event
from app.services.run_view import WIB, as_utc, to_iso_z

ALLOWED_RUN_STATUSES = (
    ProjectStatus.DRAFT,
    ProjectStatus.NEEDS_REVISION,
    ProjectStatus.SUBMITTED,
)


def _clean_text(value: str, field: str, maximum: int) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ApiError(400, "VALIDATION_ERROR", f"Medan {field} wajib diisi.")
    if len(cleaned) > maximum:
        raise ApiError(400, "VALIDATION_ERROR", f"Medan {field} maksimum {maximum} karakter.")
    return cleaned


def _year_wib(deadline_at: datetime | None, now: datetime | None = None) -> int:
    if deadline_at is None:
        reference = as_utc(now) if now is not None else datetime.now(UTC)
        return reference.astimezone(WIB).year
    return as_utc(deadline_at).astimezone(WIB).year


async def _latest_draft(session: AsyncSession, project_id: uuid.UUID) -> Document | None:
    pattern = re.compile(r"^v(\d+)$")
    drafts = list(
        await session.scalars(
            sa.select(Document).where(
                Document.project_id == project_id,
                Document.kind == DocumentKind.DRAFT,
            )
        )
    )
    if not drafts:
        return None
    return max(
        drafts,
        key=lambda item: (
            int(pattern.fullmatch(item.version_label or "").group(1))
            if pattern.fullmatch(item.version_label or "")
            else 0,
            to_iso_z(item.created_at) or "",
            str(item.id),
        ),
    )


async def _latest_guide(session: AsyncSession, project_id: uuid.UUID) -> Document | None:
    return await session.scalar(
        sa.select(Document)
        .where(
            Document.project_id == project_id,
            Document.kind == DocumentKind.GUIDE,
        )
        .order_by(Document.created_at.desc(), Document.id.desc())
        .limit(1)
    )


async def _explicit_document(
    session: AsyncSession,
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    kind: DocumentKind,
) -> Document:
    document = await session.get(Document, document_id)
    if document is None or document.project_id != project_id or document.kind != kind:
        raise ApiError(400, "VALIDATION_ERROR", "Dokumen yang dipilih tidak sesuai jenis proyek.")
    return document


async def _matching_active_ruleset_id(
    session: AsyncSession,
    project: Project,
    ruleset_id: uuid.UUID | None,
    *,
    now: datetime | None = None,
) -> uuid.UUID | None:
    filters = [
        Ruleset.status == RulesetStatus.ACTIVE,
        Ruleset.institution == project.institution,
        Ruleset.proposal_type == project.proposal_type,
        Ruleset.year == _year_wib(project.deadline_at, now),
    ]
    if project.scheme_code:
        filters.append(Ruleset.scheme_code == project.scheme_code)
    statement = sa.select(Ruleset.id).where(*filters)
    if ruleset_id is not None:
        statement = statement.where(Ruleset.id == ruleset_id)
    return await session.scalar(
        statement.order_by(Ruleset.scheme_code, Ruleset.version.desc(), Ruleset.id).limit(1)
    )


async def _resolve_run_documents(
    session: AsyncSession,
    project: Project,
    *,
    draft_document_id: uuid.UUID | None,
    guide_document_id: uuid.UUID | None,
    ruleset_id: uuid.UUID | None,
    now: datetime | None = None,
) -> tuple[Document | None, Document | None]:
    draft = (
        await _explicit_document(session, project.id, draft_document_id, DocumentKind.DRAFT)
        if draft_document_id is not None
        else await _latest_draft(session, project.id)
    )
    guide = (
        await _explicit_document(session, project.id, guide_document_id, DocumentKind.GUIDE)
        if guide_document_id is not None
        else await _latest_guide(session, project.id)
    )
    missing: list[str] = []
    if draft is None:
        missing.append("draft")
    if (
        guide is None
        and await _matching_active_ruleset_id(session, project, ruleset_id, now=now) is None
    ):
        missing.append("guide")
    if missing:
        raise ApiError(
            409,
            "MISSING_DOCUMENTS",
            "Dokumen panduan atau draf belum lengkap.",
            details={"missing": missing},
        )
    return draft, guide


async def _validate_selected_ruleset(
    session: AsyncSession,
    ruleset_id: uuid.UUID | None,
) -> None:
    if ruleset_id is None:
        return
    if await session.get(Ruleset, ruleset_id) is None:
        raise ApiError(400, "VALIDATION_ERROR", "ruleset_id tidak ditemukan.")


async def begin_project_run(
    session: AsyncSession,
    project: Project,
    user: User,
    *,
    goal: str,
    ruleset_id: uuid.UUID | None,
    guide_document_id: uuid.UUID | None,
    draft_document_id: uuid.UUID | None,
    now: datetime,
    settings: Settings,
) -> tuple[Run, dict[str, Any]]:
    """Validasi dan siapkan run queued tanpa commit; pemanggil yang commit."""
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang boleh mengakses aksi ini.")
    if project.data_consent_at is None:
        raise ApiError(409, "CONSENT_REQUIRED", "Persetujuan pemrosesan data belum diberikan.")
    active = await session.scalar(
        sa.select(Run.id)
        .where(Run.project_id == project.id, Run.status.in_(ACTIVE_RUN_STATUSES))
        .limit(1)
    )
    if active is not None:
        raise ApiError(409, "RUN_IN_PROGRESS", "Sudah ada pemeriksaan aktif untuk proyek ini.")
    if project.status not in ALLOWED_RUN_STATUSES:
        raise ApiError(409, "PROJECT_LOCKED", "Proyek sudah terkunci untuk pemeriksaan baru.")

    cleaned_goal = _clean_text(goal, "goal", 1000)
    await _validate_selected_ruleset(session, ruleset_id)
    draft_document, _guide_document = await _resolve_run_documents(
        session,
        project,
        draft_document_id=draft_document_id,
        guide_document_id=guide_document_id,
        ruleset_id=ruleset_id,
        now=now,
    )
    resolved_ruleset_id = ruleset_id or await _matching_active_ruleset_id(
        session, project, None, now=now
    )

    started_at = as_utc(now)
    run = Run(
        id=uuid.uuid4(),
        project_id=project.id,
        ruleset_id=resolved_ruleset_id,
        base_document_id=draft_document.id if draft_document is not None else None,
        goal=cleaned_goal,
        status=RunStatus.QUEUED,
        created_by=user.id,
        created_at=started_at,
    )
    project.status = ProjectStatus.CHECKING
    project.goal = cleaned_goal
    project.retention_expires_at = started_at + timedelta(days=settings.data_retention_days)
    project.updated_at = started_at
    session.add(run)
    await session.flush()
    record_audit(
        session,
        project_id=project.id,
        action="run.started",
        target_type="run",
        target_id=run.id,
        actor_id=user.id,
        run_id=run.id,
        metadata={"run_id": str(run.id), "base_document_id": str(run.base_document_id)},
        now=started_at,
    )
    event = await record_event(
        session,
        run,
        "status",
        message="Pemeriksaan masuk antrean.",
        payload={"status": RunStatus.QUEUED.value},
        now=started_at,
    )
    await session.flush()
    return run, event


def schedule_if_needed(app_state: Any, settings: Settings, run: Run) -> None:
    """Jadwalkan graf di latar belakang bila worker antrean mati."""
    if settings.worker_enabled:
        return
    graph = getattr(app_state, "agent_graph", None)
    session_factory = getattr(app_state, "session_factory", None)
    if graph is not None and session_factory is not None:
        from app.services.agent_runner import schedule_run_graph

        schedule_run_graph(app_state, graph, session_factory, run.id)
