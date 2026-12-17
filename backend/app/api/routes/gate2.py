"""Endpoint Gerbang 2: otorisasi peninjau untuk pengiriman paket.

Kontrak ``docs/KONTRAK_API.md`` §5.9. Endpoint keputusan menulis ``approvals``,
``audit_log``, dan status run dalam satu transaksi, lalu melanjutkan graf
LangGraph yang berhenti di ``gate2_authorize``.
"""

from __future__ import annotations

import logging
import uuid

import sqlalchemy as sa
from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.agent.graph import resume_gate2
from app.api.deps import BrokerDep, CurrentUser, SessionDep, SettingsDep, ensure_run_access
from app.api.errors import ApiError
from app.db.models import Approval, ApprovalDecision, Project, Run, RunStatus, User
from app.services.gate2 import decide_gate2
from app.services.idempotency import (
    normalize_key,
    recall,
    remember,
    request_fingerprint,
)
from app.services.run_events import record_event

logger = logging.getLogger("telisik.api.gate2")

router = APIRouter(prefix="/runs", tags=["approvals"])

NOTE_MAX_LENGTH = 1000
RESUME_FAILED_MESSAGE = "Agen gagal dilanjutkan. Keputusan tetap tersimpan dan gerbang menunggu."


class Gate2Request(BaseModel):
    """Isi ``POST /runs/{run_id}/gate2``."""

    decision: str = Field(pattern="^(authorize|reject)$")
    note: str | None = Field(default=None, max_length=NOTE_MAX_LENGTH)


async def _load_run(session: SessionDep, run_id: uuid.UUID, user: User) -> tuple[Run, Project]:
    run = await session.get(Run, run_id)
    if run is None:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    project = await session.get(Project, run.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_run_access(run, project, user)
    return run, project


@router.post("/{run_id}/gate2", status_code=202)
async def submit_gate2(
    run_id: uuid.UUID,
    body: Gate2Request,
    request: Request,
    session: SessionDep,
    user: CurrentUser,
    broker: BrokerDep,
    settings: SettingsDep,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
) -> JSONResponse:
    """Simpan keputusan Gerbang 2 lalu lanjutkan agen.

    Wajib header ``Idempotency-Key``. Kunci yang sama dengan isi yang sama
    memutar ulang respons pertama tanpa menulis ulang keputusan. Hak akses
    diperiksa sebelum kunci dibaca supaya respons tersimpan tidak bocor ke
    pengguna lain.
    """
    key = normalize_key(idempotency_key)
    scope = f"gate2:{run_id}"
    payload = body.model_dump(mode="json")
    fingerprint = request_fingerprint(scope, payload)

    run = await session.get(Run, run_id)
    if run is None:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    project = await session.get(Project, run.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")

    # Cek peninjau terlebih dahulu sebelum ensure_run_access
    if project.reviewer_id is None:
        raise ApiError(409, "REVIEWER_UNASSIGNED", "Peninjau belum ditugaskan untuk proyek ini.")
    if project.reviewer_id != user.id:
        raise ApiError(
            403, "FORBIDDEN", "Hanya peninjau yang ditugaskan yang boleh memutuskan Gerbang 2."
        )

    replay = await recall(session, key, scope, fingerprint)
    if replay is not None:
        return JSONResponse(status_code=replay["status"], content=replay["body"])

    result = await decide_gate2(
        session,
        run,
        project,
        user,
        payload["decision"],
        payload["note"],
        retention_days=settings.data_retention_days,
    )
    await session.commit()

    for event in result.events:
        broker.publish(run_id, event)

    status = await _resume_agent(request, run_id, result.status, result.authorized)
    response_body = {"run_id": str(run_id), "status": status}
    remember(session, key, scope, fingerprint, 202, response_body)
    await session.commit()
    return JSONResponse(status_code=202, content=response_body)


@router.post("/{run_id}/send", status_code=202)
async def resend_package(
    run_id: uuid.UUID,
    request: Request,
    session: SessionDep,
    user: CurrentUser,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
) -> JSONResponse:
    """Kirim ulang paket yang gagal setelah otorisasi Gerbang 2 sah.

    Tidak dipakai alur normal frontend. Wajib ``Idempotency-Key`` dan baris
    otorisasi Gerbang 2 yang sudah ada; run harus berstatus ``failed`` agar
    pengiriman yang sudah berhasil tidak terkirim ganda.
    """
    key = normalize_key(idempotency_key)
    scope = f"send:{run_id}"
    fingerprint = request_fingerprint(scope, {})

    run = await session.get(Run, run_id)
    if run is None:
        raise ApiError(404, "NOT_FOUND", "Pemeriksaan tidak ditemukan.")
    project = await session.get(Project, run.project_id)
    if project is None:
        raise ApiError(404, "NOT_FOUND", "Proyek tidak ditemukan.")
    ensure_run_access(run, project, user)

    replay = await recall(session, key, scope, fingerprint)
    if replay is not None:
        return JSONResponse(status_code=replay["status"], content=replay["body"])

    authorized = await session.scalar(
        sa.select(sa.func.count())
        .select_from(Approval)
        .where(
            Approval.run_id == run_id,
            Approval.gate == 2,
            Approval.decision == ApprovalDecision.AUTHORIZE,
        )
    )
    if int(authorized or 0) == 0:
        raise ApiError(409, "APPROVAL_REQUIRED", "Belum ada otorisasi Gerbang 2.")
    if run.status != RunStatus.FAILED:
        raise ApiError(
            409,
            "GATE_NOT_PENDING",
            "Paket hanya dapat dikirim ulang setelah kegagalan pengiriman.",
        )

    status = await _resume_agent(request, run_id, RunStatus.RUNNING.value, True)
    response_body = {"run_id": str(run_id), "status": status}
    remember(session, key, scope, fingerprint, 202, response_body)
    await session.commit()
    return JSONResponse(status_code=202, content=response_body)


async def _resume_agent(
    request: Request, run_id: uuid.UUID, decided_status: str, authorized: bool
) -> str:
    """Lanjutkan graf setelah commit dan kembalikan status run yang sebenarnya.

    Keputusan manusia sudah tersimpan permanen. Bila graf gagal dilanjutkan,
    status dikembalikan ke ``awaiting_gate2`` seperti bunyi kontrak §8.4 butir 5,
    kegagalan dicatat sebagai event ``error`` tanpa isi proposal, dan keputusan
    tetap berlaku.
    """
    graph = getattr(request.app.state, "agent_graph", None)
    if graph is not None:
        try:
            await resume_gate2(graph, run_id, run_status=decided_status, authorized=authorized)
        except Exception:  # noqa: BLE001 - kegagalan agen tidak boleh membatalkan gerbang
            logger.exception("resume graf Gerbang 2 gagal untuk run %s", run_id)
            await _hold_gate(request, run_id)
    return await _current_status(request, run_id)


async def _hold_gate(request: Request, run_id: uuid.UUID) -> None:
    """Kembalikan run yang gagal dilanjutkan ke status menunggu keputusan."""
    session_factory = request.app.state.session_factory
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None or run.status != RunStatus.RUNNING:
            return
        run.status = RunStatus.AWAITING_GATE2
        await record_event(
            session,
            run,
            "error",
            message=RESUME_FAILED_MESSAGE,
            payload={"code": "GATE_RESUME_FAILED"},
        )
        await session.commit()


async def _current_status(request: Request, run_id: uuid.UUID) -> str:
    session_factory = request.app.state.session_factory
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        return run.status.value if run is not None else RunStatus.AWAITING_GATE2.value
