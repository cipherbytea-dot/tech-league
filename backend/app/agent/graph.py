"""Graf agen LangGraph dengan jeda Persetujuan Final.

Graf ini mengendalikan satu tahap persetujuan manusia. Node
``final_approval`` memanggil ``interrupt()`` LangGraph sehingga graf berhenti
sebelum node tulis permanen mana pun berjalan. Node ``execute_revisions``
menjaga invarian: menolak lanjut bila ada temuan yang menuntut revisi tanpa
keputusan Persetujuan Final yang lengkap dan sah.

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
    Artifact,
    ArtifactKind,
    Project,
    ProjectStatus,
    Revision,
    Run,
    RunStatus,
)
from app.services.audit import record_audit
from app.services.final_approval import (
    FINAL_APPROVAL_GATE,
    final_approval_complete,
    pending_approvals,
)
from app.services.monitoring import schedule_monitoring
from app.services.package import build_package, save_package_artifact
from app.services.run_events import record_event
from app.tools.send_package import send_package
from app.tools.write_revision import write_revision


class ApprovalRequiredError(RuntimeError):
    """Revisi diminta tanpa keputusan Persetujuan Final yang sah."""


class AgentGraphState(TypedDict, total=False):
    """State minimal graf agen."""

    run_id: str
    project_id: str
    status: str
    pending: list[dict[str, Any]]
    approvals_complete: bool
    revision_allowed: bool
    revision_id: str


def _uuid(value: str | UUID) -> UUID:
    return value if isinstance(value, UUID) else UUID(str(value))


async def _final_approval_payload(session: Any, run: Run) -> dict[str, Any]:
    """Payload interrupt Persetujuan Final: temuan ``open`` dan pratinjau revisi."""
    pending = await pending_approvals(session, run)
    return {
        "gate": FINAL_APPROVAL_GATE,
        "run_id": str(run.id),
        "findings": pending["findings"],
        "revisions_preview": pending["revisions_preview"],
    }


def build_agent_graph(
    session_factory: Any,
    *,
    checkpointer: Any = None,
    storage_root: str | None = None,
    settings: Settings | None = None,
) -> Any:
    """Rakit dan kompilasi graf agen dengan checkpointer.

    ``session_factory`` adalah ``async_sessionmaker`` aplikasi. Checkpointer
    bawaan ``InMemorySaver`` menyimpan jeda di proses; keputusan tetap tersimpan
    di tabel ``approvals``, jadi proses baru dapat melanjutkan dari basis data.
    """

    async def load_context(state: AgentGraphState) -> AgentGraphState:
        async with session_factory() as session:
            run = await session.get(Run, _uuid(state["run_id"]))
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            pending = await pending_approvals(session, run)
            complete = await final_approval_complete(session, run.id)
            return {
                "project_id": str(run.project_id),
                "status": run.status.value,
                "pending": pending["findings"],
                "approvals_complete": complete,
            }

    async def final_approval(state: AgentGraphState) -> AgentGraphState:
        """Jeda LangGraph: berhenti sampai seluruh temuan diputuskan."""
        async with session_factory() as session:
            run = await session.get(Run, _uuid(state["run_id"]))
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            if await final_approval_complete(session, run.id):
                return {"approvals_complete": True}
            payload = await _final_approval_payload(session, run)

        while True:
            interrupt(payload)
            async with session_factory() as session:
                run = await session.get(Run, _uuid(state["run_id"]))
                if run is None:
                    raise LookupError("Run tidak ditemukan.")
                if await final_approval_complete(session, run.id):
                    return {"approvals_complete": True}
                payload = await _final_approval_payload(session, run)

    async def execute_revisions(state: AgentGraphState) -> AgentGraphState:
        """Tulis berkas revisi baru setelah keputusan Persetujuan Final sah."""
        run_id = _uuid(state["run_id"])
        async with session_factory() as session:
            allowed = await final_approval_complete(session, run_id)
            if not allowed:
                raise ApprovalRequiredError(
                    "Revisi tidak boleh ditulis sebelum seluruh keputusan Persetujuan Final sah."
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

    async def package_and_send(state: AgentGraphState) -> AgentGraphState:
        """Kirim paket final setelah keputusan Persetujuan Final lengkap.

        ``send_package`` sendiri memverifikasi kelengkapan keputusan dan
        menolak dengan ``APPROVAL_REQUIRED`` bila belum lengkap. Kegagalan kirim
        dicatat sebagai event ``error`` dan run ditandai ``failed`` agar
        pengiriman ulang memakai ``POST /send``.
        """
        run_id = _uuid(state["run_id"])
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

    def route_after_load(state: AgentGraphState) -> str:
        if state.get("status") == RunStatus.AWAITING_APPROVAL.value and not state.get(
            "approvals_complete"
        ):
            return "final_approval"
        return "execute_revisions"

    graph = StateGraph(AgentGraphState)
    graph.add_node("load_context", load_context)
    graph.add_node("final_approval", final_approval)
    graph.add_node("execute_revisions", execute_revisions)
    graph.add_node("package_and_send", package_and_send)
    graph.add_edge(START, "load_context")
    graph.add_conditional_edges(
        "load_context",
        route_after_load,
        {"final_approval": "final_approval", "execute_revisions": "execute_revisions"},
    )
    graph.add_edge("final_approval", "execute_revisions")
    graph.add_edge("execute_revisions", "package_and_send")
    graph.add_edge("package_and_send", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())


def graph_config(run_id: str | UUID) -> dict[str, Any]:
    """Konfigurasi thread LangGraph; ``thread_id`` = ``run_id``."""
    return {"configurable": {"thread_id": str(run_id)}}


async def resume_final_approval(
    graph: Any,
    run_id: str | UUID,
    *,
    run_status: str | None = None,
) -> dict[str, Any] | None:
    """Lanjutkan graf sesuai keadaan: jeda Persetujuan Final atau mulai baru."""
    config = graph_config(run_id)
    snapshot = await graph.aget_state(config)
    pending = tuple(snapshot.next) if snapshot is not None else ()
    if "final_approval" in pending:
        return await graph.ainvoke(Command(resume={"run_id": str(run_id)}), config)
    if run_status is None or run_status == RunStatus.RUNNING.value:
        return await graph.ainvoke({"run_id": str(run_id)}, config)
    return None


__all__ = [
    "AgentGraphState",
    "ApprovalRequiredError",
    "build_agent_graph",
    "graph_config",
    "resume_final_approval",
]
