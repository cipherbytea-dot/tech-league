"""Graf agen LangGraph dengan Persetujuan Final otomatis.

Node ``final_approval`` memutuskan temuan secara otomatis atas nama pemilik
proyek sebelum node tulis permanen berjalan. Node ``execute_revisions`` tetap
menjaga invarian: menolak lanjut bila Persetujuan Final belum lengkap dan sah.

State sengaja hanya berisi nilai yang aman diserialisasi (string, list, bool).
Sumber kebenaran domain tetap tabel ``runs``, ``findings``, dan ``approvals``;
API tidak bergantung pada tabel internal checkpointer (kontrak §7.5).
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from typing import Any, TypedDict
from uuid import UUID

import sqlalchemy as sa
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from app.agent.nodes.deterministic import (
    ensure_ruleset,
    read_and_measure,
    run_deterministic_checks,
)
from app.agent.nodes.find_replacement import find_replacements
from app.agent.nodes.plan import plan_work as build_plan
from app.agent.nodes.plan import resolve_goal
from app.agent.nodes.references import verify_references
from app.agent.nodes.triage import triage_run
from app.config import Settings
from app.db.models import (
    Artifact,
    ArtifactKind,
    Finding,
    FindingStatus,
    Project,
    ProjectStatus,
    Revision,
    Run,
    RunStatus,
    User,
)
from app.services.audit import record_audit
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.final_approval import (
    auto_resolve_final_approval,
    final_approval_complete,
    pending_approvals,
)
from app.services.monitoring import schedule_monitoring
from app.services.openalex import OpenAlexClient
from app.services.package import build_package, save_package_artifact
from app.services.reasoning import (
    INVALID_RESPONSE,
    PROPOSAL_SYSTEM_PROMPT,
    PROVIDER_NOT_CONFIGURED,
    ReasoningProvider,
)
from app.services.revision_payload import InvalidEditPayload, validate_edit_payload
from app.services.rulesets import RuleExtractionProvider
from app.services.run_events import (
    RunEventBroker,
    emit_thought,
    record_event,
    record_llm_degraded,
)
from app.services.run_plan import close_completed_plan, set_plan_step
from app.tools.send_package import send_package
from app.tools.write_revision import write_revision


class ApprovalRequiredError(RuntimeError):
    """Revisi diminta tanpa keputusan Persetujuan Final yang sah."""


class AgentGraphState(TypedDict, total=False):
    """State minimal graf agen."""

    run_id: str
    project_id: str
    goal: str
    proposal_type: str
    status: str
    pending: list[dict[str, Any]]
    approvals_complete: bool
    revision_allowed: bool
    revision_id: str
    plan: list[dict[str, Any]]
    proposals: list[dict[str, Any]]
    findings_count: int
    penggugur_open: int
    catatan_open: int
    readiness_score: int
    measurements: dict[str, Any] | None


def _uuid(value: str | UUID) -> UUID:
    return value if isinstance(value, UUID) else UUID(str(value))


def _proposal_prompt(target: dict[str, Any]) -> str:
    evidence = json.dumps(target["evidence"], ensure_ascii=False, default=str)
    return (
        f"Kode temuan: {target['code']}\n"
        f"Judul: {target['title']}\n"
        f"Deskripsi: {target['description']}\n"
        f"Bukti: {evidence}\n"
        "Susun satu usulan perbaikan terstruktur."
    )


def _valid_proposal(payload: Any) -> dict[str, Any] | None:
    """Usulan model wajib lolos skema aksi revisi yang sama dengan §6.11."""
    if not isinstance(payload, dict):
        return None
    try:
        return validate_edit_payload(payload)
    except InvalidEditPayload:
        return None


def build_agent_graph(
    session_factory: Any,
    *,
    checkpointer: Any = None,
    storage_root: str | None = None,
    settings: Settings | None = None,
    reasoning_provider: ReasoningProvider | None = None,
    rule_extraction_provider: RuleExtractionProvider | None = None,
    crossref: CrossrefClient | None = None,
    openalex: OpenAlexClient | None = None,
    doaj: DoajClient | None = None,
    broker: RunEventBroker | None = None,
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
            project = await session.get(Project, run.project_id)
            pending = await pending_approvals(session, run)
            complete = await final_approval_complete(session, run.id)
            return {
                "project_id": str(run.project_id),
                "goal": resolve_goal(run.goal, project.goal if project else None),
                "proposal_type": project.proposal_type.value if project else "penelitian",
                "status": run.status.value,
                "pending": pending["findings"],
                "approvals_complete": complete,
            }

    async def plan_work(state: AgentGraphState) -> AgentGraphState:
        """Susun rencana kerja dari goal; fallback deterministik terlihat."""
        plan = await build_plan(
            session_factory,
            _uuid(state["run_id"]),
            goal=state.get("goal"),
            reasoning_provider=reasoning_provider,
            storage_root=storage_root,
        )
        return {"plan": plan}

    async def build_proposals(state: AgentGraphState) -> AgentGraphState:
        """Isi ``proposal`` temuan ``open`` yang masih kosong dari model; tanpa provider no-op."""
        run_id = _uuid(state["run_id"])
        await set_plan_step(
            session_factory,
            broker,
            run_id,
            "build_proposals",
            "running",
        )
        if reasoning_provider is None:
            async with session_factory() as session:
                run = await session.get(Run, run_id)
                if run is not None:
                    await emit_thought(
                        session,
                        run,
                        source="build_proposals",
                        summary="LLM tidak dikonfigurasi; usulan perbaikan dilewati.",
                        planner="fallback_deterministic",
                    )
                    await record_llm_degraded(
                        session,
                        run,
                        code=PROVIDER_NOT_CONFIGURED,
                    )
                    await session.commit()
            await set_plan_step(
                session_factory,
                broker,
                run_id,
                "build_proposals",
                "done",
            )
            return {"proposals": []}
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            findings = list(
                await session.scalars(
                    sa.select(Finding)
                    .where(
                        Finding.run_id == run_id,
                        Finding.status == FindingStatus.OPEN,
                    )
                    .order_by(Finding.created_at, Finding.id)
                )
            )
            targets = [
                {
                    "id": finding.id,
                    "code": finding.code,
                    "title": finding.title,
                    "description": finding.description,
                    "evidence": finding.evidence,
                }
                for finding in findings
                if finding.proposal is None
            ]
        if not targets:
            await set_plan_step(
                session_factory,
                broker,
                run_id,
                "build_proposals",
                "done",
            )
            return {"proposals": []}
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            await emit_thought(
                session,
                run,
                source="build_proposals",
                summary=f"Menyusun usulan perbaikan untuk {len(targets)} temuan.",
                planner="model",
            )
            await session.commit()
        proposed: list[dict[str, Any]] = []
        first_error: str | None = None
        for target in targets:
            result = await reasoning_provider.complete_json_result(
                _proposal_prompt(target),
                system=PROPOSAL_SYSTEM_PROMPT,
                caller="build_proposals",
            )
            if not result.ok:
                first_error = first_error or result.error_code or INVALID_RESPONSE
                continue
            proposal = _valid_proposal(result.value)
            if proposal is None:
                first_error = first_error or INVALID_RESPONSE
                continue
            proposed.append({"finding_id": target["id"], "proposal": proposal})
        now = datetime.now(UTC)
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            for item in proposed:
                finding = await session.get(Finding, item["finding_id"])
                if (
                    finding is None
                    or finding.proposal is not None
                    or finding.status != FindingStatus.OPEN
                ):
                    continue
                finding.proposal = item["proposal"]
                finding.updated_at = now
            if first_error is not None:
                await record_llm_degraded(session, run, code=first_error)
            await record_event(
                session,
                run,
                "tool_result",
                tool_name="build_proposals",
                message="Usulan perbaikan disusun.",
                payload={"status": "done", "proposed": len(proposed)},
            )
            await session.commit()
        await set_plan_step(
            session_factory,
            broker,
            run_id,
            "build_proposals",
            "done",
        )
        return {"proposals": [item["proposal"] for item in proposed]}

    async def ensure_ruleset_node(state: AgentGraphState) -> AgentGraphState:
        """Mulai run dan pastikan ruleset tersedia sebelum pemeriksaan."""
        await ensure_ruleset(
            session_factory,
            _uuid(state["run_id"]),
            storage_root=storage_root,
            settings=settings,
            provider=rule_extraction_provider,
        )
        return {}

    async def read_and_measure_node(state: AgentGraphState) -> AgentGraphState:
        """Baca dokumen dan ukur format; teruskan pengukuran ke kepatuhan."""
        measurements = await read_and_measure(
            session_factory,
            _uuid(state["run_id"]),
            storage_root=storage_root,
        )
        return {"measurements": measurements}

    async def deterministic_checks(state: AgentGraphState) -> AgentGraphState:
        """Jalankan kepatuhan format, lintas-cek sitasi, dan konsistensi angka."""
        count = await run_deterministic_checks(
            session_factory,
            _uuid(state["run_id"]),
            storage_root=storage_root,
            measurements=state.get("measurements"),
        )
        return {"findings_count": count}

    async def verify_references_node(state: AgentGraphState) -> AgentGraphState:
        """Verifikasi pustaka bila ketiga klien metadata tersedia."""
        if crossref is None or openalex is None or doaj is None:
            return {}
        await verify_references(
            session_factory,
            _uuid(state["run_id"]),
            crossref=crossref,
            openalex=openalex,
            doaj=doaj,
            storage_root=storage_root,
        )
        return {}

    async def find_replacement_node(state: AgentGraphState) -> AgentGraphState:
        """Cari pengganti hanya untuk referensi problem; selain itu skipped."""
        await find_replacements(
            session_factory,
            _uuid(state["run_id"]),
            crossref=crossref,
            openalex=openalex,
        )
        return {}

    async def triage_and_score_node(state: AgentGraphState) -> AgentGraphState:
        """Hitung skor kesiapan tanpa menghentikan run."""
        total, penggugur, catatan, score = await triage_run(
            session_factory,
            _uuid(state["run_id"]),
        )
        return {
            "findings_count": total,
            "penggugur_open": penggugur,
            "catatan_open": catatan,
            "readiness_score": score,
        }

    async def final_approval(state: AgentGraphState) -> AgentGraphState:
        """Putuskan temuan secara otomatis lalu lanjutkan revisions dan kirim."""
        run_id = _uuid(state["run_id"])
        await set_plan_step(
            session_factory,
            broker,
            run_id,
            "final_approval",
            "running",
        )
        result = None
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            if not await final_approval_complete(session, run.id):
                project = await session.get(Project, run.project_id)
                if project is None:
                    raise LookupError("Proyek tidak ditemukan.")
                owner = await session.get(User, project.owner_id)
                if owner is None:
                    raise LookupError("Pemilik proyek tidak ditemukan.")
                result = await auto_resolve_final_approval(session, run, project, owner)
                await session.commit()
        if result is not None and broker is not None:
            for event in result.events:
                broker.publish(run_id, event)
        await set_plan_step(
            session_factory,
            broker,
            run_id,
            "final_approval",
            "done",
        )
        return {"approvals_complete": True}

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

        await set_plan_step(
            session_factory,
            broker,
            run_id,
            "write_revision",
            "running",
        )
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
                await set_plan_step(
                    session_factory,
                    broker,
                    run_id,
                    "write_revision",
                    "skipped",
                )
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
        await set_plan_step(
            session_factory,
            broker,
            run_id,
            "write_revision",
            "done",
        )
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

        await set_plan_step(
            session_factory,
            broker,
            run_id,
            "send_package",
            "running",
        )
        result = await send_package(session_factory, run_id=run_id, settings=settings)

        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise LookupError("Run tidak ditemukan.")
            if not result["ok"] and result["error"]["code"] in (
                "ALREADY_SENT",
                "RUN_NOT_ACTIVE",
            ):
                await set_plan_step(
                    session_factory,
                    broker,
                    run_id,
                    "send_package",
                    "done",
                )
                await close_completed_plan(session_factory, broker, run_id)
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
        await set_plan_step(
            session_factory,
            broker,
            run_id,
            "send_package",
            "done" if result["ok"] else "skipped",
        )
        if result["ok"]:
            await close_completed_plan(session_factory, broker, run_id)
        return {}

    def route_after_plan(state: AgentGraphState) -> str:
        """Run baru lewat pipeline cek; run persetujuan melewati pipeline."""
        if state.get("status") == RunStatus.QUEUED.value:
            return "ensure_ruleset"
        return "build_proposals"

    def route_after_load(state: AgentGraphState) -> str:
        if not state.get("approvals_complete"):
            return "final_approval"
        return "execute_revisions"

    graph = StateGraph(AgentGraphState)
    graph.add_node("load_context", load_context)
    graph.add_node("plan_work", plan_work)
    graph.add_node("ensure_ruleset", ensure_ruleset_node)
    graph.add_node("read_and_measure", read_and_measure_node)
    graph.add_node("run_deterministic_checks", deterministic_checks)
    graph.add_node("verify_references", verify_references_node)
    graph.add_node("triage_and_score", triage_and_score_node)
    graph.add_node("find_replacement", find_replacement_node)
    graph.add_node("build_proposals", build_proposals)
    graph.add_node("final_approval", final_approval)
    graph.add_node("execute_revisions", execute_revisions)
    graph.add_node("package_and_send", package_and_send)
    graph.add_edge(START, "load_context")
    graph.add_edge("load_context", "plan_work")
    graph.add_conditional_edges(
        "plan_work",
        route_after_plan,
        {
            "ensure_ruleset": "ensure_ruleset",
            "build_proposals": "build_proposals",
        },
    )
    graph.add_edge("ensure_ruleset", "read_and_measure")
    graph.add_edge("read_and_measure", "run_deterministic_checks")
    graph.add_edge("run_deterministic_checks", "verify_references")
    graph.add_edge("verify_references", "triage_and_score")
    graph.add_edge("triage_and_score", "find_replacement")
    graph.add_edge("find_replacement", "build_proposals")
    graph.add_conditional_edges(
        "build_proposals",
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
