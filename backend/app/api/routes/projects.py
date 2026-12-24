"""Endpoint proyek: daftar, detail, buat, persetujuan data, dan mulai run."""

from __future__ import annotations

import logging
import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    BrokerDep,
    CurrentUser,
    NowDep,
    SessionDep,
    SettingsDep,
    ensure_project_access,
)
from app.api.errors import ApiError
from app.db.models import (
    ACTIVE_RUN_STATUSES,
    CitationStyle,
    Document,
    DocumentKind,
    Project,
    ProjectStatus,
    ProposalType,
    Role,
    Ruleset,
    RulesetStatus,
    Run,
    RunStatus,
    User,
)
from app.services.agent_runner import schedule_run_graph
from app.services.audit import record_audit
from app.services.project_deletion import delete_project_data
from app.services.reference_store import counts_by_project
from app.services.run_events import record_event
from app.services.run_view import (
    WIB,
    as_utc,
    build_project_payload,
    days_remaining_wib,
    deadline_label,
    deadline_state,
    document_badge_payload,
    finding_summaries_by_run,
    latest_draft_documents,
    latest_run,
    project_summary,
    to_iso_z,
)
from app.services.version_memory import build_timeline

router = APIRouter(prefix="/projects", tags=["projects"])
logger = logging.getLogger("telisik.projects")

DEFAULT_LIMIT = 20
MAX_LIMIT = 100
VERSION_PATTERN = re.compile(r"^v(\d+)$")
RULESET_MISSING_MESSAGE = "Pustaka aturan belum tersedia; unggah panduan untuk membangunnya."
RULESET_TYPE_MISMATCH_MESSAGE = (
    "Jenis proposal tidak cocok dengan skema yang dipilih. "
    "Pilih jenis proposal yang sesuai dengan skema."
)


class CreateProjectRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    scheme_code: str = Field(default="", max_length=50)
    scheme_name: str = Field(default="", max_length=200)
    institution: str = Field(min_length=1, max_length=160)
    proposal_type: ProposalType = ProposalType.PENELITIAN
    deadline_at: datetime | None = None
    citation_style: CitationStyle = CitationStyle.AUTO


class ConsentRequest(BaseModel):
    accepted: bool


class StartRunRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=1000)
    ruleset_id: uuid.UUID | None = None
    guide_document_id: uuid.UUID | None = None
    draft_document_id: uuid.UUID | None = None


def _clean_text(value: str, field: str, maximum: int) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ApiError(400, "VALIDATION_ERROR", f"Medan {field} wajib diisi.")
    if len(cleaned) > maximum:
        raise ApiError(400, "VALIDATION_ERROR", f"Medan {field} maksimum {maximum} karakter.")
    return cleaned


def _clean_optional_text(value: str, field: str, maximum: int) -> str:
    cleaned = value.strip()
    if len(cleaned) > maximum:
        raise ApiError(400, "VALIDATION_ERROR", f"Medan {field} maksimum {maximum} karakter.")
    return cleaned


def _year_wib(deadline_at: datetime | None, now: datetime | None = None) -> int:
    """Tahun proyek dari tenggat WIB, atau tahun WIB saat ini bila tenggat kosong."""
    if deadline_at is None:
        reference = as_utc(now) if now is not None else datetime.now(UTC)
        return reference.astimezone(WIB).year
    return as_utc(deadline_at).astimezone(WIB).year


def _require_owner(project: Project, user: User) -> None:
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang boleh mengakses aksi ini.")


async def _load_project(session: AsyncSession, project_id: uuid.UUID) -> Project:
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    return project


async def _validate_ruleset_proposal_type(
    session: AsyncSession,
    *,
    scheme_code: str,
    institution: str,
    proposal_type: ProposalType,
    year: int,
) -> None:
    """Tolak jenis proposal yang tidak cocok bila skema sudah punya ruleset aktif."""
    if not scheme_code:
        return
    available_types = set(
        await session.scalars(
            sa.select(Ruleset.proposal_type)
            .where(
                Ruleset.status == RulesetStatus.ACTIVE,
                Ruleset.scheme_code == scheme_code,
                Ruleset.institution == institution,
                Ruleset.year == year,
            )
            .distinct()
        )
    )
    if available_types and proposal_type not in available_types:
        raise ApiError(400, "VALIDATION_ERROR", RULESET_TYPE_MISMATCH_MESSAGE)


async def _ruleset_warnings(
    session: AsyncSession,
    *,
    scheme_code: str,
    institution: str,
    proposal_type: ProposalType,
    year: int,
) -> list[dict[str, str]]:
    filters = [
        Ruleset.status == RulesetStatus.ACTIVE,
        Ruleset.institution == institution,
        Ruleset.proposal_type == proposal_type,
        Ruleset.year == year,
    ]
    if scheme_code:
        filters.append(Ruleset.scheme_code == scheme_code)
    available = await session.scalar(sa.select(Ruleset.id).where(*filters).limit(1))
    if available is not None:
        return []
    return [{"code": "RULESET_MISSING", "message": RULESET_MISSING_MESSAGE}]


@router.post("", status_code=201)
async def create_project(
    body: CreateProjectRequest,
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
) -> dict[str, Any]:
    """Buat proyek draft milik peneliti, dengan peringatan ruleset bila belum ada."""
    if user.role != Role.PENELITI:
        raise ApiError(403, "FORBIDDEN", "Hanya peneliti yang dapat membuat proyek.")
    title = _clean_text(body.title, "title", 200)
    scheme_code = _clean_optional_text(body.scheme_code, "scheme_code", 50)
    scheme_name = _clean_optional_text(body.scheme_name, "scheme_name", 200)
    institution = _clean_text(body.institution, "institution", 160)
    project_year = _year_wib(body.deadline_at, now)
    await _validate_ruleset_proposal_type(
        session,
        scheme_code=scheme_code,
        institution=institution,
        proposal_type=body.proposal_type,
        year=project_year,
    )
    warnings = await _ruleset_warnings(
        session,
        scheme_code=scheme_code,
        institution=institution,
        proposal_type=body.proposal_type,
        year=project_year,
    )
    project = Project(
        id=uuid.uuid4(),
        owner_id=user.id,
        title=title,
        scheme_code=scheme_code,
        scheme_name=scheme_name,
        institution=institution,
        proposal_type=body.proposal_type,
        deadline_at=as_utc(body.deadline_at) if body.deadline_at is not None else None,
        citation_style=body.citation_style,
        status=ProjectStatus.DRAFT,
        created_at=now,
        updated_at=now,
    )
    session.add(project)
    await session.flush()
    record_audit(
        session,
        project_id=project.id,
        action="project.created",
        target_type="project",
        target_id=project.id,
        actor_id=user.id,
        now=now,
    )
    await session.commit()
    payload = await build_project_payload(session, project, now=now)
    payload["warnings"] = warnings
    return payload


@router.post("/{project_id}/consent")
async def give_consent(
    project_id: uuid.UUID,
    body: ConsentRequest,
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    """Catat persetujuan pemrosesan data eksplisit dan masa simpan retensi."""
    project = await _load_project(session, project_id)
    _require_owner(project, user)
    if not body.accepted:
        raise ApiError(400, "CONSENT_DECLINED", "Persetujuan pemrosesan data ditolak.")
    consent_at = as_utc(now)
    retention = consent_at + timedelta(days=settings.data_retention_days)
    project.data_consent_at = consent_at
    project.retention_expires_at = retention
    project.updated_at = consent_at
    record_audit(
        session,
        project_id=project.id,
        action="consent.granted",
        target_type="project",
        target_id=project.id,
        actor_id=user.id,
        metadata={"retention_days": settings.data_retention_days},
        now=consent_at,
    )
    await session.commit()
    return {
        "data_consent_at": to_iso_z(consent_at),
        "retention_expires_at": to_iso_z(retention),
    }


def _version_number(label: str | None) -> int:
    match = VERSION_PATTERN.fullmatch(label or "")
    return int(match.group(1)) if match else 0


async def _latest_draft(session: AsyncSession, project_id: uuid.UUID) -> Document | None:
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
            _version_number(item.version_label),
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


def _project_year(project: Project, now: datetime | None = None) -> int:
    return _year_wib(project.deadline_at, now)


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
        Ruleset.year == _project_year(project, now),
    ]
    if project.scheme_code:
        filters.append(Ruleset.scheme_code == project.scheme_code)
    statement = sa.select(Ruleset.id).where(*filters)
    if ruleset_id is not None:
        statement = statement.where(Ruleset.id == ruleset_id)
    return await session.scalar(
        statement.order_by(
            Ruleset.scheme_code,
            Ruleset.version.desc(),
            Ruleset.id,
        ).limit(1)
    )


async def _resolve_run_documents(
    session: AsyncSession,
    project: Project,
    body: StartRunRequest,
    *,
    now: datetime | None = None,
) -> tuple[Document | None, Document | None]:
    draft = (
        await _explicit_document(session, project.id, body.draft_document_id, DocumentKind.DRAFT)
        if body.draft_document_id is not None
        else await _latest_draft(session, project.id)
    )
    guide = (
        await _explicit_document(session, project.id, body.guide_document_id, DocumentKind.GUIDE)
        if body.guide_document_id is not None
        else await _latest_guide(session, project.id)
    )
    missing: list[str] = []
    if draft is None:
        missing.append("draft")
    if (
        guide is None
        and await _matching_active_ruleset_id(
            session,
            project,
            body.ruleset_id,
            now=now,
        )
        is None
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
    ruleset = await session.get(Ruleset, ruleset_id)
    if ruleset is None:
        raise ApiError(400, "VALIDATION_ERROR", "ruleset_id tidak ditemukan.")


@router.post("/{project_id}/runs", status_code=202)
async def start_project_run(
    project_id: uuid.UUID,
    body: StartRunRequest,
    request: Request,
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
    broker: BrokerDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    """Mulai pemeriksaan baru berstatus queued dan pindahkan proyek ke checking.

    Setelah commit, graf LangGraph dijadwalkan di latar belakang sehingga run
    berpindah ke ``running`` lalu ``awaiting_approval`` tanpa menunggu respons.
    """
    project = await _load_project(session, project_id)
    _require_owner(project, user)
    if project.data_consent_at is None:
        raise ApiError(409, "CONSENT_REQUIRED", "Persetujuan pemrosesan data belum diberikan.")
    active = await session.scalar(
        sa.select(Run.id)
        .where(
            Run.project_id == project.id,
            Run.status.in_(ACTIVE_RUN_STATUSES),
        )
        .limit(1)
    )
    if active is not None:
        raise ApiError(409, "RUN_IN_PROGRESS", "Sudah ada pemeriksaan aktif untuk proyek ini.")
    if project.status not in (ProjectStatus.DRAFT, ProjectStatus.NEEDS_REVISION):
        raise ApiError(409, "PROJECT_LOCKED", "Proyek sudah terkunci untuk pemeriksaan baru.")

    goal = _clean_text(body.goal, "goal", 1000)
    await _validate_selected_ruleset(session, body.ruleset_id)
    draft_document, _guide_document = await _resolve_run_documents(
        session,
        project,
        body,
        now=now,
    )
    resolved_ruleset_id = body.ruleset_id or await _matching_active_ruleset_id(
        session,
        project,
        None,
        now=now,
    )

    started_at = as_utc(now)
    run = Run(
        id=uuid.uuid4(),
        project_id=project.id,
        ruleset_id=resolved_ruleset_id,
        base_document_id=draft_document.id if draft_document is not None else None,
        goal=goal,
        status=RunStatus.QUEUED,
        created_by=user.id,
        created_at=started_at,
    )
    project.status = ProjectStatus.CHECKING
    project.goal = goal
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
    view = await record_event(
        session,
        run,
        "status",
        message="Pemeriksaan masuk antrean.",
        payload={"status": RunStatus.QUEUED.value},
        now=started_at,
    )
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise ApiError(
            409,
            "RUN_IN_PROGRESS",
            "Sudah ada pemeriksaan aktif untuk proyek ini.",
        ) from error
    broker.publish(run.id, view)
    graph = getattr(request.app.state, "agent_graph", None)
    session_factory = getattr(request.app.state, "session_factory", None)
    if not settings.worker_enabled and graph is not None and session_factory is not None:
        schedule_run_graph(request.app.state, graph, session_factory, run.id)
    return {
        "run_id": str(run.id),
        "status": RunStatus.QUEUED.value,
        "created_at": to_iso_z(run.created_at),
    }


@router.get("")
async def list_projects(
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
    status: ProjectStatus | None = None,
    q: str | None = Query(None, max_length=200),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Daftar proyek milik peneliti, dengan filter status dan pencarian."""
    filters: list[Any] = [Project.owner_id == user.id]
    if status is not None:
        filters.append(Project.status == status)

    term = (q or "").strip()
    if term:
        pattern = f"%{_escape_like(term)}%"
        filters.append(
            sa.or_(
                Project.title.ilike(pattern, escape="\\"),
                Project.scheme_name.ilike(pattern, escape="\\"),
            )
        )

    total = await session.scalar(sa.select(sa.func.count()).select_from(Project).where(*filters))
    status_order = sa.case(
        (Project.status == ProjectStatus.NEEDS_REVISION, 0),
        (Project.status == ProjectStatus.CHECKING, 1),
        (Project.status == ProjectStatus.DRAFT, 2),
        (Project.status == ProjectStatus.SUBMITTED, 3),
        else_=4,
    )
    projects = list(
        await session.scalars(
            sa.select(Project)
            .where(*filters)
            .order_by(
                status_order,
                Project.deadline_at.is_(None),
                Project.deadline_at,
                Project.created_at.desc(),
            )
            .offset(offset)
            .limit(limit)
        )
    )
    project_ids = [project.id for project in projects]
    runs = await _latest_runs_by_project(session, project_ids)
    counts = await counts_by_project(session, project_ids)
    documents = await latest_draft_documents(session, project_ids)
    findings = await finding_summaries_by_run(session, [run.id for run in runs.values()])

    items = []
    for project in projects:
        run = runs.get(project.id)
        item = project_summary(project, run, counts=counts.get(project.id), now=now)
        item["document_badge"] = document_badge_payload(documents.get(project.id))
        item["finding_summary"] = findings.get(run.id) if run is not None else None
        items.append(item)

    return {
        "items": items,
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


async def _latest_runs_by_project(
    session: AsyncSession,
    project_ids: list[uuid.UUID],
) -> dict[uuid.UUID, Run]:
    """Satu kueri untuk run terbaru tiap proyek, bukan satu kueri per baris."""
    if not project_ids:
        return {}

    statement = (
        sa.select(Run)
        .where(Run.project_id.in_(project_ids))
        .order_by(Run.project_id, Run.created_at.desc(), Run.id.desc())
    )
    latest: dict[uuid.UUID, Run] = {}
    for run in await session.scalars(statement):
        latest.setdefault(run.project_id, run)
    return latest


def _escape_like(term: str) -> str:
    """Escape karakter wildcard agar pencarian diperlakukan literal."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("/{project_id}")
async def get_project(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
) -> dict[str, Any]:
    """Detail proyek untuk kepala Ruang Kerja dan panel pelacakan."""
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    return await build_project_payload(session, project, now=now)


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: uuid.UUID,
    request: Request,
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
) -> Response:
    """Hapus proyek milik pemilik beserta dokumen, revisi, audit, dan artifact."""
    project = await _load_project(session, project_id)
    _require_owner(project, user)
    graph = getattr(request.app.state, "agent_graph", None)
    checkpointer = getattr(graph, "checkpointer", None)
    result = await delete_project_data(
        session,
        project,
        storage_root=settings.storage_root or None,
        checkpointer=checkpointer,
    )
    logger.info(
        "Proyek dihapus: hash=%s files=%s",
        result.project_hash,
        result.files_deleted,
    )
    return Response(status_code=204)


@router.get("/{project_id}/readiness")
async def get_readiness(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
) -> dict[str, Any]:
    """Kesiapan pengajuan: hitung mundur tenggat WIB dan jumlah penggugur terbuka."""
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)

    current_run = await latest_run(session, project_id)
    days = days_remaining_wib(project.deadline_at, now)

    return {
        "project_id": str(project.id),
        "latest_run_id": str(current_run.id) if current_run else None,
        "penggugur_open": current_run.penggugur_open if current_run else 0,
        "catatan_open": current_run.catatan_open if current_run else 0,
        "readiness_score": current_run.readiness_score if current_run else None,
        "deadline_at": to_iso_z(project.deadline_at),
        "deadline_label": deadline_label(project.deadline_at),
        "days_remaining_wib": days,
        "deadline_state": deadline_state(days),
        "status": project.status.value if current_run else ProjectStatus.DRAFT.value,
    }


@router.get("/{project_id}/runs")
async def list_project_runs(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Linimasa versi proyek beserta kode temuan yang sudah hilang.

    Progres dihitung dari ``findings.code``: kode yang sama dianggap isu yang
    sama (kontrak §5.11). Urutan ``created_at`` menurun, versi terbaru dulu.
    """
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    items, total = await build_timeline(session, project.id, limit=limit, offset=offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}
