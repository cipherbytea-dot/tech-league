"""Endpoint Gerbang 1: pratinjau keputusan dan kiriman keputusan pengusul.

Kontrak ``docs/KONTRAK_API.md`` §5.9. Endpoint keputusan menulis ``approvals``,
``findings.status``, ``audit_log``, dan status run dalam satu transaksi, lalu
melanjutkan graf LangGraph yang berhenti di ``gate1_review``.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.agent.graph import resume_gate1
from app.api.deps import BrokerDep, CurrentUser, SessionDep, ensure_run_access
from app.api.errors import ApiError
from app.db.models import Project, Run, User
from app.services.gate1 import decide_gate1, pending_approvals
from app.services.idempotency import (
    normalize_key,
    recall,
    remember,
    request_fingerprint,
)

logger = logging.getLogger("telisik.api.gate1")

router = APIRouter(prefix="/runs", tags=["approvals"])

NOTE_MAX_LENGTH = 1000


class DecisionItem(BaseModel):
    """Satu keputusan pengusul untuk satu temuan."""

    finding_id: str
    decision: str
    edited_payload: dict[str, Any] | None = None
    note: str | None = Field(default=None, max_length=NOTE_MAX_LENGTH)


class Gate1Request(BaseModel):
    """Isi ``POST /runs/{run_id}/gate1``."""

    decisions: list[DecisionItem]


async def _load_run(session: SessionDep, run_id: uuid.UUID, user: User) -> tuple[Run, Project]:
    run = await session.get(Run, run_id)
    if run is None:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    project = await session.get(Project, run.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_run_access(run, project, user)
    return run, project


@router.get("/{run_id}/approvals")
async def get_approvals(
    run_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
) -> dict[str, Any]:
    """Keadaan gerbang yang sedang menunggu: temuan dan pratinjau revisi."""
    run, _project = await _load_run(session, run_id, user)
    return await pending_approvals(session, run)


@router.post("/{run_id}/gate1", status_code=202)
async def submit_gate1(
    run_id: uuid.UUID,
    body: Gate1Request,
    request: Request,
    session: SessionDep,
    user: CurrentUser,
    broker: BrokerDep,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
) -> JSONResponse:
    """Simpan keputusan Gerbang 1 lalu lanjutkan agen.

    Wajib header ``Idempotency-Key``. Kunci yang sama dengan isi yang sama
    memutar ulang respons pertama tanpa menulis ulang keputusan.
    """
    key = normalize_key(idempotency_key)
    scope = f"gate1:{run_id}"
    payload = body.model_dump(mode="json")
    fingerprint = request_fingerprint(scope, payload)

    replay = await recall(session, key, scope, fingerprint)
    if replay is not None:
        return JSONResponse(status_code=replay["status"], content=replay["body"])

    run, project = await _load_run(session, run_id, user)
    result = await decide_gate1(session, run, project, user, payload["decisions"])
    response_body = {"run_id": result.run_id, "status": result.status}
    remember(session, key, scope, fingerprint, 202, response_body)
    await session.commit()

    for event in result.events:
        broker.publish(run_id, event)

    await _resume_agent(request, run_id)
    return JSONResponse(status_code=202, content=response_body)


async def _resume_agent(request: Request, run_id: uuid.UUID) -> None:
    """Lanjutkan graf setelah commit; kegagalan tidak membatalkan keputusan.

    Keputusan manusia sudah tersimpan permanen. Bila graf gagal dilanjutkan,
    status run tetap seperti yang tertulis dan jejaknya masuk log aplikasi
    tanpa isi proposal.
    """
    graph = getattr(request.app.state, "agent_graph", None)
    if graph is None:
        return
    try:
        await resume_gate1(graph, run_id)
    except Exception:  # noqa: BLE001 - kegagalan agen tidak boleh membatalkan gerbang
        logger.exception("resume graf Gerbang 1 gagal untuk run %s", run_id)
