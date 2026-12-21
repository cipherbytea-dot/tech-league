"""Endpoint run, daftar event, aliran SSE, dan pembatalan."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

import sqlalchemy as sa
from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import StreamingResponse

from app.api.deps import (
    BrokerDep,
    CurrentUser,
    SessionDep,
    SettingsDep,
    ensure_run_access,
)
from app.api.errors import ApiError
from app.db.models import (
    ACTIVE_RUN_STATUSES,
    Confidence,
    FindingStatus,
    Project,
    ProjectStatus,
    Run,
    RunEvent,
    RunStatus,
    Severity,
    User,
)
from app.services.audit import record_audit
from app.services.finding_store import finding_payload, load_run_findings
from app.services.run_events import (
    EventRejected,
    event_view,
    record_event,
    stream_run_events,
)
from app.services.run_view import run_payload

router = APIRouter(prefix="/runs", tags=["runs"])

DEFAULT_EVENT_LIMIT = 100
MAX_EVENT_LIMIT = 500
DEFAULT_FINDING_LIMIT = 20
MAX_FINDING_LIMIT = 100


async def _load_run(
    session: SessionDep,
    run_id: uuid.UUID,
    user: User,
) -> tuple[Run, Project]:
    run = await session.get(Run, run_id)
    if run is None:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    project = await session.get(Project, run.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_run_access(run, project, user)
    return run, project


@router.get("/{run_id}")
async def get_run(
    run_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Ringkasan run beserta rencana kerja dan skor kesiapan."""
    run, _project = await _load_run(session, run_id, user)
    return run_payload(run)


@router.get("/{run_id}/findings")
async def list_run_findings(
    run_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    severity: Annotated[Severity | None, Query()] = None,
    status: Annotated[FindingStatus | None, Query()] = None,
    confidence: Annotated[Confidence | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_FINDING_LIMIT)] = DEFAULT_FINDING_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    """Daftar temuan satu run dengan bukti; urut penggugur dulu (§5.7)."""
    run, _project = await _load_run(session, run_id, user)
    rows, total = await load_run_findings(
        session,
        run.id,
        severity=severity,
        status=status,
        confidence=confidence,
        limit=limit,
        offset=offset,
    )
    return {
        "items": [finding_payload(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{run_id}/events")
async def get_events(
    run_id: uuid.UUID,
    request: Request,
    session: SessionDep,
    user: CurrentUser,
    broker: BrokerDep,
    settings: SettingsDep,
    stream: bool = Query(False),
    after_seq: int | None = Query(None, ge=0),
    limit: int = Query(DEFAULT_EVENT_LIMIT, ge=1, le=MAX_EVENT_LIMIT),
    offset: int = Query(0, ge=0),
    last_event_id: str | None = Header(None, alias="Last-Event-ID"),
) -> Any:
    """Daftar event berhalaman atau aliran ``text/event-stream``."""
    await _load_run(session, run_id, user)
    from_seq = _resolve_after_seq(after_seq, last_event_id)

    if stream:
        generator = stream_run_events(
            run_id,
            from_seq,
            request.app.state.session_factory,
            broker,
            heartbeat_seconds=settings.sse_heartbeat_seconds,
            poll_seconds=settings.sse_poll_seconds,
            batch_limit=settings.event_batch_limit,
        )
        # Lepaskan koneksi permintaan sebelum stream panjang; generator memakai
        # sesi sendiri per pembacaan.
        await session.close()
        return StreamingResponse(
            generator,
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    total = await session.scalar(
        sa.select(sa.func.count())
        .select_from(RunEvent)
        .where(RunEvent.run_id == run_id, RunEvent.seq > from_seq)
    )
    statement = (
        sa.select(RunEvent)
        .where(RunEvent.run_id == run_id, RunEvent.seq > from_seq)
        .order_by(RunEvent.seq)
        .offset(offset)
        .limit(limit)
    )
    rows = (await session.scalars(statement)).all()
    return {
        "items": [event_view(row) for row in rows],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


def _resolve_after_seq(after_seq: int | None, last_event_id: str | None) -> int:
    """``after_seq`` menang; ``Last-Event-ID`` dipakai bila tidak dikirim."""
    if after_seq is not None:
        return after_seq
    if last_event_id is None:
        return 0
    try:
        return max(0, int(last_event_id))
    except ValueError:
        return 0


@router.post("/{run_id}/cancel", status_code=202)
async def cancel_run(
    run_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    broker: BrokerDep,
) -> dict[str, Any]:
    """Batalkan run aktif; hanya pemilik proyek yang boleh."""
    run, project = await _load_run(session, run_id, user)
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang dapat membatalkan.")
    if run.status not in ACTIVE_RUN_STATUSES:
        raise ApiError(409, "RUN_NOT_ACTIVE", "Pemeriksaan ini sudah tidak aktif.")

    now = datetime.now(UTC)
    # Perubahan bersyarat: hanya satu permintaan yang boleh menang, walau dua
    # permintaan datang bersamaan. Pemeriksaan status di atas hanya pintasan.
    result = await session.execute(
        sa.update(Run)
        .where(Run.id == run_id, Run.status.in_(ACTIVE_RUN_STATUSES))
        .values(status=RunStatus.CANCELLED, finished_at=now)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise ApiError(409, "RUN_NOT_ACTIVE", "Pemeriksaan ini sudah tidak aktif.")

    locked = await session.get(Run, run_id, populate_existing=True)
    if locked is None:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    project.status = (
        ProjectStatus.NEEDS_REVISION
        if locked.penggugur_open + locked.catatan_open > 0
        else ProjectStatus.DRAFT
    )
    try:
        view = await record_event(
            session,
            locked,
            "status",
            message="Pemeriksaan dibatalkan oleh pemilik proyek.",
            payload={"status": RunStatus.CANCELLED.value},
        )
    except EventRejected as error:
        raise ApiError(500, error.code, error.message) from error
    record_audit(
        session,
        project_id=project.id,
        action="run.cancelled",
        target_type="run",
        target_id=locked.id,
        actor_id=user.id,
        run_id=locked.id,
        metadata={"run_id": str(locked.id), "reason_code": "owner_request"},
        now=now,
    )
    await session.commit()
    broker.publish(run_id, view)
    return {"run_id": str(locked.id), "status": locked.status.value}
