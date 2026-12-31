"""Endpoint percakapan agen di Ruang Kerja."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, NowDep, SessionDep, SettingsDep, ensure_project_access
from app.api.errors import ApiError
from app.db.models import ChatMessage, ChatRole, Project, Run
from app.services.chat import (
    MAX_MESSAGE_CHARS,
    chat_message_payload,
    clean_message,
    decide_chat,
)
from app.services.run_events import RunEventBroker
from app.services.run_start import begin_project_run, schedule_if_needed
from app.services.run_view import latest_run

router = APIRouter(prefix="/projects", tags=["chat"])
DEFAULT_LIMIT = 50
MAX_LIMIT = 100


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)


def _require_owner(project: Project, user: CurrentUser) -> None:
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "Hanya pemilik proyek yang boleh mengakses percakapan.")


async def _load_project(session: SessionDep, project_id: uuid.UUID, user: CurrentUser) -> Project:
    project = await session.get(Project, project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_project_access(project, user)
    _require_owner(project, user)
    return project


async def _findings_summary(session: SessionDep, run: Run | None) -> list[dict[str, str]]:
    if run is None:
        return []
    from app.db.models import Finding

    rows = await session.scalars(
        sa.select(Finding)
        .where(Finding.run_id == run.id)
        .order_by(Finding.created_at, Finding.id)
        .limit(20)
    )
    return [
        {
            "code": row.code,
            "title": row.title,
            "severity": row.severity.value,
            "status": row.status.value,
        }
        for row in rows
    ]


@router.get("/{project_id}/chat")
async def list_chat_messages(
    project_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Riwayat percakapan proyek, urut terlama lebih dulu."""
    project = await _load_project(session, project_id, user)
    total = await session.scalar(
        sa.select(sa.func.count())
        .select_from(ChatMessage)
        .where(ChatMessage.project_id == project.id)
    )
    rows = list(
        await session.scalars(
            sa.select(ChatMessage)
            .where(ChatMessage.project_id == project.id)
            .order_by(ChatMessage.created_at, ChatMessage.id)
            .offset(offset)
            .limit(limit)
        )
    )
    return {
        "items": [chat_message_payload(row) for row in rows],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }


@router.post("/{project_id}/chat", status_code=201)
async def send_chat_message(
    project_id: uuid.UUID,
    body: ChatMessageRequest,
    request: Request,
    session: SessionDep,
    user: CurrentUser,
    now: NowDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    """Simpan pesan pengguna, balas dengan agen, dan mulai run bila diminta."""
    project = await _load_project(session, project_id, user)
    try:
        message = clean_message(body.message)
    except ValueError as error:
        raise ApiError(400, "VALIDATION_ERROR", str(error)) from error

    run = await latest_run(session, project.id)
    history = list(
        await session.scalars(
            sa.select(ChatMessage)
            .where(ChatMessage.project_id == project.id)
            .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
            .limit(50)
        )
    )
    history.reverse()
    current_goal = project.goal or (run.goal if run is not None else "")
    provider = getattr(request.app.state, "reasoning_provider", None)
    findings = await _findings_summary(session, run)
    decision = await decide_chat(
        provider,
        project=project,
        run=run,
        findings=findings,
        history=history,
        current_goal=current_goal,
        message=message,
    )

    started_run: Run | None = None
    started_event: dict[str, Any] | None = None
    action = "none"
    reply = decision.reply
    if decision.action in ("start_run", "rerun"):
        if run is not None and decision.action == "start_run":
            action = "rerun"
        else:
            action = decision.action
        try:
            started_run, started_event = await begin_project_run(
                session,
                project,
                user,
                goal=decision.goal or message[:1000],
                ruleset_id=None,
                guide_document_id=None,
                draft_document_id=None,
                now=now,
                settings=settings,
            )
        except ApiError as error:
            started_run = None
            action = "none"
            reply = f"Pemeriksaan belum dapat dimulai: {error.message}"
    if started_run is None:
        project.goal = decision.goal or current_goal or None

    stamp = now if isinstance(now, datetime) else datetime.now(UTC)
    user_row = ChatMessage(
        project_id=project.id,
        role=ChatRole.USER,
        content=message,
        created_at=stamp,
    )
    assistant_row = ChatMessage(
        project_id=project.id,
        role=ChatRole.ASSISTANT,
        content=reply,
        created_at=stamp + timedelta(milliseconds=1),
    )
    session.add_all([user_row, assistant_row])
    await session.flush()
    await session.commit()

    if started_run is not None and started_event is not None:
        broker: RunEventBroker = request.app.state.broker
        broker.publish(started_run.id, started_event)
        schedule_if_needed(request.app.state, settings, started_run)

    return {
        "user_message": chat_message_payload(user_row),
        "assistant_message": chat_message_payload(assistant_row),
        "goal": project.goal or decision.goal,
        "action": action,
        "run_id": str(started_run.id) if started_run is not None else None,
    }
