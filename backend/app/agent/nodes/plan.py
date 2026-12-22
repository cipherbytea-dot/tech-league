"""Node ``plan_work``: rencana kerja berbasis ``goal`` dengan fallback terlihat.

Model memilih dan mengurutkan langkah dari katalog alat; validasi murni membuang
langkah tidak valid. Bila model tidak tersedia atau gagal, rencana kanonik
deterministik dipakai dan alasannya tercatat di event ``plan``. Ringkasan
penalaran tidak pernah memuat isi proposal.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.prompts.plan_prompt import PLAN_SYSTEM_PROMPT, build_plan_prompt
from app.agent.utils.plan_validator import validate_model_plan
from app.db.models import (
    Document,
    Project,
    Ruleset,
    Run,
    RunStatus,
)
from app.db.models import Reference as ReferenceRecord
from app.services.document_text import detect_format
from app.services.final_approval import PLAN_ACTION
from app.services.reasoning import (
    INVALID_RESPONSE,
    PROVIDER_NOT_CONFIGURED,
    ReasoningProvider,
)
from app.services.rulesets import load_rules
from app.services.run_events import emit_thought, record_event, record_llm_degraded
from app.services.run_view import deadline_label
from app.services.storage import resolve_storage_path
from app.tools import TOOL_CATALOG
from app.tools.crosscheck_citations import crosscheck_citations
from app.tools.envelope import ToolError

logger = logging.getLogger("telisik.agent.plan")

DEFAULT_GOAL = "Pemeriksaan kepatuhan proposal terhadap panduan"
MAX_NOTES_LENGTH = 240
REASON_PROVIDER_MISSING = PROVIDER_NOT_CONFIGURED
REASON_MODEL_FAILED = "model_call_failed"
REASON_INVALID_PAYLOAD = "invalid_plan_payload"
REASON_EMPTY_PLAN = "no_valid_steps"
CANONICAL_PLAN_STEPS: tuple[tuple[str, str], ...] = (
    ("read_document", "Membaca dokumen"),
    ("measure_format", "Mengukur format"),
    ("build_checklist", "Menyusun daftar periksa"),
    ("check_compliance", "Memeriksa kepatuhan"),
    ("crosscheck_citations", "Lintas-cek sitasi"),
    ("check_numbers", "Memeriksa konsistensi angka"),
    ("query_crossref", "Menanyakan Crossref"),
    ("query_openalex", "Menanyakan OpenAlex"),
    ("query_doaj", "Menanyakan DOAJ"),
    ("find_replacement", "Mencari pengganti terverifikasi"),
    (PLAN_ACTION, "Persetujuan Final"),
)
CANONICAL_ESTIMATED_MS: dict[str, int] = {
    "read_document": 5000,
    "measure_format": 8000,
    "build_checklist": 10000,
    "check_compliance": 15000,
    "crosscheck_citations": 20000,
    "check_numbers": 10000,
    "query_crossref": 15000,
    "query_openalex": 15000,
    "query_doaj": 10000,
    "find_replacement": 12000,
    PLAN_ACTION: 0,
}
CANONICAL_ACTIONS: frozenset[str] = frozenset(action for action, _ in CANONICAL_PLAN_STEPS)


def _uuid(value: str | uuid.UUID) -> uuid.UUID:
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


def resolve_goal(
    run_goal: str | None,
    project_goal: str | None,
) -> str:
    """Pilih goal: ``runs.goal`` → ``projects.goal`` → string netral."""
    for candidate in (run_goal, project_goal):
        if candidate and candidate.strip():
            return candidate.strip()
    return DEFAULT_GOAL


def _resolved_goal(
    state_goal: str | None,
    run_goal: str | None,
    project_goal: str | None,
) -> str:
    if state_goal and state_goal.strip():
        return state_goal.strip()
    return resolve_goal(run_goal, project_goal)


def _draft_format(document: Document | None) -> str:
    if document is None:
        return "docx"
    for name in (document.original_filename, document.storage_key):
        try:
            return detect_format(Path(name))
        except ToolError:
            continue
    return "docx"


async def _ruleset_summary(session: AsyncSession, run: Run) -> str:
    if run.ruleset_id is None:
        return "Belum ada ruleset terpilih; build_checklist perlu menyusun dari panduan."
    ruleset = await session.get(Ruleset, run.ruleset_id)
    rules = await load_rules(session, run.ruleset_id)
    categories = sorted({rule.category for rule in rules})
    category_text = ", ".join(categories) if categories else "tidak ada"
    name = ruleset.name if ruleset is not None else "Ruleset terpilih"
    return f"{name}: {len(rules)} aturan aktif; kategori: {category_text}."


async def _has_stored_references(session: AsyncSession, project_id: uuid.UUID) -> bool:
    count = await session.scalar(
        sa.select(sa.func.count())
        .select_from(ReferenceRecord)
        .where(ReferenceRecord.project_id == project_id)
    )
    return bool(count)


async def _read_context(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    state_goal: str | None,
) -> tuple[list[dict[str, Any]] | None, dict[str, Any] | None]:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        if run.plan:
            return run.plan, None
        project = await session.get(Project, run.project_id)
        if project is None:
            raise LookupError("Proyek tidak ditemukan.")
        document = (
            await session.get(Document, run.base_document_id)
            if run.base_document_id is not None
            else None
        )
        context: dict[str, Any] = {
            "run_status": run.status,
            "goal": _resolved_goal(state_goal, run.goal, project.goal),
            "proposal_type": project.proposal_type.value,
            "draft_format": _draft_format(document),
            "deadline_wib": deadline_label(project.deadline_at),
            "ruleset_summary": await _ruleset_summary(session, run),
            "has_stored_references": await _has_stored_references(session, project.id),
            "document_id": str(document.id) if document is not None else None,
            "storage_key": document.storage_key if document is not None else None,
            "citation_style": project.citation_style.value,
        }
        return None, context


async def _detect_references(context: dict[str, Any], storage_root: str | None) -> bool:
    if context["has_stored_references"]:
        return True
    document_id = context["document_id"]
    storage_key = context["storage_key"]
    if not document_id or not storage_key:
        return False
    resolver = lambda _document_id: resolve_storage_path(storage_key, storage_root)  # noqa: E731
    result = await asyncio.to_thread(
        crosscheck_citations,
        document_id,
        context["citation_style"],
        resolver,
    )
    if not result.get("ok"):
        return False
    data = result.get("data") or {}
    return bool(data.get("bibliography"))


def _clean_notes(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:MAX_NOTES_LENGTH]


async def _request_model_plan(
    context: dict[str, Any],
    *,
    has_references: bool,
    reasoning_provider: ReasoningProvider | None,
) -> tuple[list[dict[str, Any]] | None, str, str | None, str | None]:
    if reasoning_provider is None or not getattr(reasoning_provider, "available", True):
        return None, "", REASON_PROVIDER_MISSING, REASON_PROVIDER_MISSING
    prompt = build_plan_prompt(
        goal=context["goal"],
        proposal_type=context["proposal_type"],
        draft_format=context["draft_format"],
        deadline_wib=context["deadline_wib"],
        ruleset_summary=context["ruleset_summary"],
        tool_catalog=TOOL_CATALOG,
        has_references=has_references,
    )
    result = await reasoning_provider.complete_json_result(
        prompt,
        system=PLAN_SYSTEM_PROMPT,
    )
    if not result.ok:
        return None, "", REASON_MODEL_FAILED, result.error_code or INVALID_RESPONSE
    payload = result.value
    if not isinstance(payload, dict) or not isinstance(payload.get("steps"), list):
        return None, "", REASON_INVALID_PAYLOAD, INVALID_RESPONSE
    validation = validate_model_plan(payload, has_references=has_references)
    for entry in validation.dropped:
        logger.info("Langkah rencana model dibuang: %s", entry)
    canonical_steps: list[dict[str, Any]] = []
    for step in validation.steps:
        if step["action"] not in CANONICAL_ACTIONS:
            logger.info("Langkah rencana model bukan langkah kanonik: %s", step["action"])
            continue
        canonical_steps.append(step)
    if not canonical_steps:
        return None, "", REASON_EMPTY_PLAN, REASON_EMPTY_PLAN
    return canonical_steps, _clean_notes(payload.get("notes")), None, None


def _with_statuses(
    steps: list[dict[str, Any]],
    run_status: RunStatus,
) -> list[dict[str, Any]]:
    awaiting = run_status == RunStatus.AWAITING_APPROVAL
    final_index = next(
        (index for index, step in enumerate(steps) if step["action"] == PLAN_ACTION),
        None,
    )
    plan: list[dict[str, Any]] = []
    for index, step in enumerate(steps):
        status = "pending"
        if awaiting and final_index is not None:
            if index < final_index:
                status = "done"
            elif index == final_index:
                status = "running"
        action = step["action"]
        plan.append(
            {
                "step": index + 1,
                "action": action,
                "label": step["label"],
                "status": status,
                "reason": step.get("reason", ""),
                "estimated_ms": step.get(
                    "estimated_ms",
                    CANONICAL_ESTIMATED_MS.get(action, 0),
                ),
            }
        )
    return plan


def _canonical_steps(
    model_steps: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Struktur 11 tahap kanonik; model hanya mengisi label/estimasi per aksi."""
    overrides = {step["action"]: step for step in (model_steps or [])}
    steps: list[dict[str, Any]] = []
    for action, default_label in CANONICAL_PLAN_STEPS:
        override = overrides.get(action, {})
        steps.append(
            {
                "action": action,
                "label": override.get("label") or default_label,
                "reason": override.get("reason", ""),
                "estimated_ms": override.get(
                    "estimated_ms",
                    CANONICAL_ESTIMATED_MS.get(action, 0),
                ),
            }
        )
    return steps


async def plan_work(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str | uuid.UUID,
    *,
    goal: str | None = None,
    reasoning_provider: ReasoningProvider | None = None,
    storage_root: str | None = None,
) -> list[dict[str, Any]]:
    """Susun rencana kerja dari goal; model dulu, fallback deterministik terlihat."""
    identifier = _uuid(run_id)
    existing, context = await _read_context(session_factory, identifier, goal)
    if existing is not None:
        return existing
    assert context is not None
    has_references = await _detect_references(context, storage_root)
    model_steps, notes, reason_code, llm_error_code = await _request_model_plan(
        context,
        has_references=has_references,
        reasoning_provider=reasoning_provider,
    )
    if model_steps is not None:
        planner = "model"
        plan = _with_statuses(_canonical_steps(model_steps), context["run_status"])
        summary = notes or "Rencana kerja disusun model berdasarkan goal pengguna."
    else:
        planner = "fallback_deterministic"
        plan = _with_statuses(_canonical_steps(), context["run_status"])
        summary = f"Rencana kanonik deterministik dipakai; alasan: {reason_code}."
    async with session_factory() as session:
        run = await session.get(Run, identifier)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        if run.plan:
            return run.plan
        await emit_thought(
            session,
            run,
            source="plan_work",
            summary=summary,
            planner=planner,
        )
        if planner == "fallback_deterministic":
            await record_llm_degraded(
                session,
                run,
                code=llm_error_code or reason_code or INVALID_RESPONSE,
            )
        run.plan = plan
        payload: dict[str, Any] = {"plan": plan, "planner": planner}
        if reason_code is not None:
            payload["reason"] = reason_code
        await record_event(
            session,
            run,
            "plan",
            message="Rencana kerja disusun.",
            payload=payload,
        )
        await session.commit()
    return plan


__all__ = [
    "CANONICAL_PLAN_STEPS",
    "DEFAULT_GOAL",
    "plan_work",
    "resolve_goal",
]
