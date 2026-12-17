"""Graf agen LangGraph dengan jeda Gerbang 1.

Graf ini mengendalikan dua gerbang persetujuan. Node ``gate1_review`` memanggil
``interrupt()`` LangGraph sehingga graf berhenti sebelum node tulis permanen
mana pun berjalan. Node ``execute_revisions`` menjaga invarian: menolak lanjut
bila ada temuan yang menuntut revisi tanpa baris ``approvals`` yang sah.

State sengaja hanya berisi nilai yang aman diserialisasi (string, list, bool).
Sumber kebenaran domain tetap tabel ``runs``, ``findings``, dan ``approvals``;
API tidak bergantung pada tabel internal checkpointer (kontrak §7.5).
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Any, TypedDict
from uuid import UUID

import sqlalchemy as sa
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app.config import Settings
from app.db.models import (
    Approval,
    ApprovalDecision,
    Artifact,
    ArtifactKind,
    Finding,
    FindingStatus,
    Project,
    ProjectStatus,
    Revision,
    Run,
    RunStatus,
)
from app.services.audit import record_audit
from app.services.gate1 import pending_approvals
from app.services.monitoring import schedule_monitoring
from app.services.package import build_package, save_package_artifact
from app.services.run_events import record_event
from app.tools.send_package import send_package
from app.tools.write_revision import write_revision

GATE1 = 1
GATE2 = 2
REVISION_STATUSES = (FindingStatus.ACCEPTED, FindingStatus.EDITED)


class ApprovalRequiredError(RuntimeError):
    """Revisi diminta tanpa baris persetujuan Gerbang 1 yang sah."""


class GateGraphState(TypedDict, total=False):
    """State minimal graf gerbang."""

    run_id: str
    project_id: str
    status: str
    pending: list[dict[str, Any]]
    approvals_complete: bool
    revision_allowed: bool
    revision_id: str


def _uuid(value: str | UUID) -> UUID:
    return value if isinstance(value, UUID) else UUID(str(value))


async def _gate1_payload(session: Any, run: Run) -> dict[str, Any]:
    """Payload interrupt Gerbang 1: temuan ``open`` dan pratinjau revisi."""
    pending = await pending_approvals(session, run)
    return {
        "gate": GATE1,
        "run_id": str(run.id),
        "findings": pending["findings"],
        "revisions_preview": pending["revisions_preview"],
    }


async def _has_complete_decisions(session: Any, run_id: UUID) -> bool:
    open_count = await session.scalar(
        sa.select(sa.func.count())
        .select_from(Finding)
        .where(Finding.run_id == run_id, Finding.status == FindingStatus.OPEN)
    )
    return int(open_count or 0) == 0


async def _verify_revision_approvals(session: Any, run_id: UUID) -> bool:
    """Pastikan setiap temuan revisi punya keputusan accept/edit yang sah."""
    findings = list(
        await session.scalars(
            sa.select(Finding).where(
                Finding.run_id == run_id,
                Finding.status.in_(REVISION_STATUSES),
            )
        )
    )
    if not findings:
        return True
    approvals = list(
        await session.scalars(
            sa.select(Approval).where(
                Approval.run_id == run_id,
                Approval.gate == GATE1,
            )
        )
    )
    by_target = {item.target_id: item for item in approvals if item.target_id is not None}
    for finding in findings:
        approval = by_target.get(finding.id)
        if approval is None:
            return False
        if finding.status == FindingStatus.EDITED and approval.edited_payload is None:
            return False
        if finding.status == FindingStatus.ACCEPTED and approval.decision not in (
            ApprovalDecision.ACCEPT,
            ApprovalDecision.EDIT,
        ):
            return False
    return True


def build_agent_graph(
    session_factory: Any,
    *,
    checkpointer: Any = None,
    storage_root: str | None = None,
    settings: Settings | None = None,
) -> Any:
    """Rakit dan kompilasi graf gerbang dengan checkpointer.

    ``session_factory`` adalah ``async_sessionmaker`` aplikasi. Checkpointer
    bawaan ``InMemorySaver`` menyimpan jeda di proses; keputusan tetap tersimpan
    di tabel ``approvals``, jadi proses baru dapat melanjutkan dari basis data.
    """

    async def load_context(state: GateGraphState) -> GateGraphState:
        async with session_factory() as session:
            run = await session.get(Run, _uuid(state["run_id"]))
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            pending = await pending_approvals(session, run)
            complete = await _has_complete_decisions(session, run.id)
            return {
                "project_id": str(run.project_id),
                "status": run.status.value,
                "pending": pending["findings"],
                "approvals_complete": complete,
            }

    async def gate1_review(state: GateGraphState) -> GateGraphState:
        """Jeda LangGraph: berhenti sampai semua temuan diputuskan."""
        async with session_factory() as session:
            run = await session.get(Run, _uuid(state["run_id"]))
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            if await _has_complete_decisions(session, run.id):
                return {"approvals_complete": True}
            payload = await _gate1_payload(session, run)

        while True:
            interrupt(payload)
            async with session_factory() as session:
                run = await session.get(Run, _uuid(state["run_id"]))
                if run is None:
                    raise LookupError("Run tidak ditemukan.")
                if await _has_complete_decisions(session, run.id):
                    return {"approvals_complete": True}
                payload = await _gate1_payload(session, run)

    async def execute_revisions(state: GateGraphState) -> GateGraphState:
        """Tulis berkas revisi baru setelah keputusan Gerbang 1 sah."""
        run_id = _uuid(state["run_id"])
        async with session_factory() as session:
            allowed = await _verify_revision_approvals(session, run_id)
            if not allowed:
                raise ApprovalRequiredError(
                    "Revisi tidak boleh ditulis sebelum seluruh keputusan Gerbang 1 sah."
                )
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            existing = await session.scalar(
                sa.select(Revision).where(Revision.run_id == run_id).limit(1)
            )
            if existing is None:
                await record_event(
                    session,
                    run,
                    "tool_call",
                    tool_name="write_revision",
                    message="Menulis berkas revisi baru.",
                    payload={"status": "running"},
                )
                await session.commit()

        result = await write_revision(
            session_factory,
            run_id=run_id,
            storage_root=storage_root,
        )

        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            if not result["ok"]:
                error = result.get("error") or {}
                code = error.get("code", "INTERNAL")
                await record_event(
                    session,
                    run,
                    "tool_result",
                    tool_name="write_revision",
                    message="Revisi gagal ditulis.",
                    payload={"status": "error", "code": code},
                )
                run.status = RunStatus.FAILED
                run.error_code = code
                run.error_message = "Revisi berkas gagal ditulis."
                record_audit(
                    session,
                    project_id=run.project_id,
                    action="run.failed",
                    target_type="run",
                    target_id=run.id,
                    actor_id=None,
                    run_id=run.id,
                    metadata={"run_id": str(run.id), "error_code": code},
                    now=datetime.now(UTC),
                )
                await session.commit()
                raise RuntimeError(f"write_revision gagal: {code}")

            data = result["data"]
            revision = await session.get(Revision, _uuid(data["revision_id"]))
            if revision is None:
                raise LookupError("Revisi yang baru ditulis tidak ditemukan.")
            diff = revision.diff or []
            await record_event(
                session,
                run,
                "tool_result",
                tool_name="write_revision",
                message="Berkas revisi baru siap.",
                payload={
                    "status": "done",
                    "revision_id": data["revision_id"],
                    "output_document_id": data["output_document_id"],
                    "changed": len(diff),
                    "skipped": revision.skipped_count,
                    "warnings": revision.warnings_count,
                },
            )
            record_audit(
                session,
                project_id=run.project_id,
                action="revision.written",
                target_type="revision",
                target_id=revision.id,
                actor_id=None,
                run_id=run.id,
                metadata={
                    "revision_id": str(revision.id),
                    "output_document_id": str(revision.output_document_id),
                    "changed": len(diff),
                    "skipped": revision.skipped_count,
                    "warnings": revision.warnings_count,
                    "original_untouched": True,
                },
                now=datetime.now(UTC),
            )
            artifact = await session.scalar(
                sa.select(Artifact).where(
                    Artifact.run_id == run.id,
                    Artifact.kind == ArtifactKind.PACKAGE_ZIP,
                )
            )
            if artifact is None:
                project = await session.get(Project, run.project_id)
                if project is None:
                    raise LookupError("Proyek tidak ditemukan.")
                package_path, package_sha256 = await build_package(
                    session,
                    run,
                    project,
                    revision,
                    diff,
                    storage_root=storage_root,
                )
                package_size = os.path.getsize(package_path) if os.path.exists(package_path) else 0
                await save_package_artifact(
                    session, project, run, package_path, package_sha256, package_size
                )
            await session.commit()
            return {"revision_allowed": True, "revision_id": str(revision.id)}

    async def _gate2_authorized(run_id: UUID) -> bool:
        async with session_factory() as session:
            count = await session.scalar(
                sa.select(sa.func.count())
                .select_from(Approval)
                .where(
                    Approval.run_id == run_id,
                    Approval.gate == GATE2,
                    Approval.decision == ApprovalDecision.AUTHORIZE,
                )
            )
        return int(count or 0) > 0

    async def gate2_authorize(state: GateGraphState) -> GateGraphState:
        """Jeda LangGraph Gerbang 2; endpoint 4.3 yang melanjutkan.

        Resume tanpa baris ``authorize`` memunculkan jeda lagi, sehingga
        pengiriman ulang Gerbang 1 tidak dapat melewati Gerbang 2.
        """
        run_id = _uuid(state["run_id"])
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            # Cek apakah sudah ada otorisasi Gerbang 2
            already_authorized = await _gate2_authorized(run_id)
            if run is not None and run.status == RunStatus.RUNNING and not already_authorized:
                run.status = RunStatus.AWAITING_GATE2
                project = await session.get(Project, run.project_id)
                if project is not None:
                    project.status = ProjectStatus.AWAITING_REVIEW
                await record_event(
                    session,
                    run,
                    "gate",
                    message="Menunggu otorisasi peninjau di Gerbang 2.",
                    payload={"gate": GATE2},
                )
                await record_event(
                    session,
                    run,
                    "status",
                    message="Revisi siap; menunggu otorisasi peninjau.",
                    payload={"status": RunStatus.AWAITING_GATE2.value},
                )
                await session.commit()
        while not await _gate2_authorized(run_id):
            interrupt({"gate": GATE2, "run_id": state["run_id"]})
        return {}

    async def package_and_send(state: GateGraphState) -> GateGraphState:
        """Kirim paket final setelah otorisasi Gerbang 2 sah.

        Paket hanya dibangun dan dikirim bila baris ``approvals`` Gerbang 2
        ``authorize`` ada. Kegagalan kirim dicatat sebagai event ``error`` dan
        run ditandai ``failed`` agar pengiriman ulang memakai ``POST /send``.
        """
        run_id = _uuid(state["run_id"])
        if not await _gate2_authorized(run_id):
            return {}

        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            if run.status in (
                RunStatus.COMPLETED,
                RunStatus.CANCELLED,
                RunStatus.REJECTED,
            ):
                return {}
            await record_event(
                session,
                run,
                "tool_call",
                tool_name="send_package",
                message="Mengirim paket final ke kotak uji tim.",
                payload={"status": "running"},
            )
            await session.commit()

        result = await send_package(session_factory, run_id=run_id, settings=settings)

        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            if not result["ok"] and result["error"]["code"] in (
                "ALREADY_SENT",
                "RUN_NOT_ACTIVE",
            ):
                return {}
            if result["ok"]:
                data = result["data"]
                await record_event(
                    session,
                    run,
                    "tool_result",
                    tool_name="send_package",
                    message="Paket final terkirim ke kotak uji tim.",
                    payload={
                        "status": "done",
                        "artifact_id": data["artifact_id"],
                        "artifact_kind": data["artifact_kind"],
                        "package_sha256": data["package_sha256"],
                    },
                )
                record_audit(
                    session,
                    project_id=run.project_id,
                    action="package.sent",
                    target_type="artifact",
                    target_id=UUID(data["artifact_id"]),
                    actor_id=None,
                    run_id=run.id,
                    metadata={
                        "artifact_id": data["artifact_id"],
                        "package_sha256": data["package_sha256"],
                    },
                    now=datetime.now(UTC),
                )
                # Kontrak §5.14: paket terkirim memindahkan proyek ke submitted.
                project = await session.get(Project, run.project_id)
                if project is not None:
                    project.status = ProjectStatus.SUBMITTED
                    project.updated_at = datetime.now(UTC)
                    # Subfase 4.5: jadwalkan pemantauan referensi terverifikasi.
                    await schedule_monitoring(session, project=project)
            else:
                error = result.get("error") or {}
                code = error.get("code", "INTERNAL")
                await record_event(
                    session,
                    run,
                    "tool_result",
                    tool_name="send_package",
                    message="Pengiriman paket gagal.",
                    payload={"status": "error"},
                )
                await record_event(
                    session,
                    run,
                    "error",
                    message="Pengiriman paket gagal; paket dapat dikirim ulang.",
                    payload={"code": code},
                )
                run.status = RunStatus.FAILED
                run.error_code = code
                run.error_message = "Pengiriman paket final gagal."
                record_audit(
                    session,
                    project_id=run.project_id,
                    action="run.failed",
                    target_type="run",
                    target_id=run.id,
                    actor_id=None,
                    run_id=run.id,
                    metadata={"run_id": str(run.id), "error_code": code},
                    now=datetime.now(UTC),
                )
            await session.commit()
        return {}

    def route_after_load(state: GateGraphState) -> str:
        if state.get("status") == RunStatus.AWAITING_GATE1.value and not state.get(
            "approvals_complete"
        ):
            return "gate1_review"
        return "execute_revisions"

    graph = StateGraph(GateGraphState)
    graph.add_node("load_context", load_context)
    graph.add_node("gate1_review", gate1_review)
    graph.add_node("execute_revisions", execute_revisions)
    graph.add_node("gate2_authorize", gate2_authorize)
    graph.add_node("package_and_send", package_and_send)
    graph.add_edge(START, "load_context")
    graph.add_conditional_edges(
        "load_context",
        route_after_load,
        {"gate1_review": "gate1_review", "execute_revisions": "execute_revisions"},
    )
    graph.add_edge("gate1_review", "execute_revisions")
    graph.add_edge("execute_revisions", "gate2_authorize")
    graph.add_edge("gate2_authorize", "package_and_send")
    graph.add_edge("package_and_send", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())


def graph_config(run_id: str | UUID) -> dict[str, Any]:
    """Konfigurasi thread LangGraph; ``thread_id`` = ``run_id``."""
    return {"configurable": {"thread_id": str(run_id)}}


async def resume_gate1(
    graph: Any,
    run_id: str | UUID,
    *,
    run_status: str | None = None,
) -> dict[str, Any] | None:
    """Lanjutkan graf sesuai keadaan: jeda Gerbang 1 atau mulai baru.

    Endpoint Gerbang 1 tidak boleh melanjutkan jeda Gerbang 2. Bila run sudah
    ``awaiting_gate2`` dan tidak ada jeda ``gate1_review``, graf dibiarkan
    menunggu otorisasi peninjau (subfase 4.3).
    """
    config = graph_config(run_id)
    snapshot = await graph.aget_state(config)
    pending = tuple(snapshot.next) if snapshot is not None else ()
    if "gate1_review" in pending:
        return await graph.ainvoke(Command(resume={"run_id": str(run_id)}), config)
    if run_status is None or run_status == RunStatus.RUNNING.value:
        return await graph.ainvoke({"run_id": str(run_id)}, config)
    return None


async def resume_gate2(
    graph: Any,
    run_id: str | UUID,
    *,
    run_status: str | None = None,
    authorized: bool,
) -> dict[str, Any] | None:
    """Lanjutkan graf setelah keputusan Gerbang 2.

    Hanya dipanggil bila keputusan ``authorize`` (``authorized=True``).
    Bila ``reject``, graf tidak dilanjutkan; run status sudah ``rejected``.
    """
    if not authorized:
        return None
    config = graph_config(run_id)
    snapshot = await graph.aget_state(config)
    pending = tuple(snapshot.next) if snapshot is not None else ()
    if "gate2_authorize" in pending:
        return await graph.ainvoke(Command(resume={"run_id": str(run_id)}), config)
    if run_status is None or run_status == RunStatus.RUNNING.value:
        return await graph.ainvoke({"run_id": str(run_id)}, config)
    return None


__all__ = [
    "ApprovalRequiredError",
    "GateGraphState",
    "build_agent_graph",
    "graph_config",
    "resume_gate1",
    "resume_gate2",
]
