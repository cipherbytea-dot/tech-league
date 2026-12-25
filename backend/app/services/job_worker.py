"""Worker antrean run: menjalankan pipeline sampai status terminal.

Worker mengambil run berstatus ``queued``, mengklaimnya menjadi ``running``,
lalu menjalankan langkah deterministik, verifikasi referensi, dan fase akhir
graf. Keputusan Persetujuan Final ditangani otomatis oleh layanan domain atas
nama pemilik proyek; worker menutup rencana kerja setelah run selesai.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.graph import build_agent_graph, graph_config
from app.agent.nodes.triage import persist_triage_scores
from app.agent.state import Evidence, FindingDraft, Proposal
from app.config import Settings, load_settings
from app.db.models import (
    TERMINAL_RUN_STATUSES,
    Confidence,
    Document,
    DocumentKind,
    Finding,
    FindingStatus,
    Project,
    ProjectStatus,
    Reference,
    ReferenceStatus,
    Run,
    RunStatus,
    Severity,
)
from app.services.audit import record_audit
from app.services.cache import build_default_cache
from app.services.doaj import DoajClient
from app.services.monitoring import build_crossref_client
from app.services.openalex import OpenAlexClient
from app.services.reference_store import save_outcome
from app.services.reference_verification import (
    ReferenceQuery,
    VerificationOutcome,
    verify_reference,
)
from app.services.revision_payload import InvalidEditPayload, validate_edit_payload
from app.services.rulesets import load_rules
from app.services.run_events import RunEventBroker, append_event, lock_run, record_event
from app.services.run_view import as_utc
from app.services.storage import resolve_storage_path
from app.tools.build_checklist import build_checklist
from app.tools.check_compliance import check_compliance
from app.tools.check_numbers import check_numbers
from app.tools.crosscheck_citations import crosscheck_citations
from app.tools.find_replacement import find_replacement
from app.tools.measure_format import measure_format
from app.tools.read_document import read_document

logger = logging.getLogger("telisik.worker")

WIB = ZoneInfo("Asia/Jakarta")
WORKER_POLL_SECONDS = 2.0
MAX_MESSAGE = 300
MAX_EXCERPT = 300
TOOL_READ = "read_document"
TOOL_MEASURE = "measure_format"
TOOL_CHECKLIST = "build_checklist"
TOOL_COMPLIANCE = "check_compliance"
TOOL_CITATIONS = "crosscheck_citations"
TOOL_NUMBERS = "check_numbers"
TOOL_REPLACEMENT = "find_replacement"
TOOL_CROSSREF = "query_crossref"
TOOL_OPENALEX = "query_openalex"
TOOL_DOAJ = "query_doaj"

PLAN_STEPS: tuple[tuple[str, str], ...] = (
    ("ensure_ruleset", "Menyiapkan pustaka aturan"),
    ("read_and_measure", "Membaca dan mengukur draf"),
    ("run_deterministic_checks", "Memeriksa kepatuhan, sitasi, dan angka"),
    ("verify_references", "Memverifikasi daftar pustaka"),
    ("triage_and_score", "Menghitung skor kesiapan"),
    ("find_replacement", "Mencari referensi pengganti"),
    ("build_proposals", "Menyusun usulan perbaikan"),
    ("final_approval", "Memutuskan temuan (otomatis)"),
)
STEP_NUMBERS = {action: index for index, (action, _label) in enumerate(PLAN_STEPS, start=1)}
ALLOWED_PROPOSALS = frozenset(
    {
        "set_margin",
        "set_font_family",
        "set_font_size",
        "set_line_spacing",
        "normalize_citation_style",
    }
)
REFERENCE_FINDING_CODES = frozenset({"REFERENCE_RETRACTED", "SITASI_TANPA_RUJUKAN"})
REFERENCE_RULE_CODES = ("CITATION_TWO_WAY", "CITATION_STYLE", "MIN_REFERENCES")


class WorkerFailure(RuntimeError):
    """Kegagalan pipeline yang sudah dipetakan ke kode galat kontrak."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class WorkerState:
    """Data kerja satu run selama pipeline pra-persetujuan berjalan."""

    run_id: uuid.UUID
    project_id: uuid.UUID
    plan: list[dict[str, Any]]
    draft_id: uuid.UUID
    storage_key: str
    document_format: str
    project_meta: dict[str, Any]
    ruleset_id: uuid.UUID | None = None
    rules: list[Any] = field(default_factory=list)
    measurements: dict[str, Any] = field(default_factory=dict)
    findings: list[dict[str, Any]] = field(default_factory=list)
    bibliography: list[dict[str, Any]] = field(default_factory=list)
    unmatched: list[dict[str, Any]] = field(default_factory=list)
    uncited: list[dict[str, Any]] = field(default_factory=list)
    citation_style: str = "auto"
    retracted_queries: list[ReferenceQuery] = field(default_factory=list)


def initial_plan() -> list[dict[str, Any]]:
    """Rencana kerja awal dengan seluruh langkah berstatus ``pending``."""
    return [
        {"step": index, "action": action, "label": label, "status": "pending"}
        for index, (action, label) in enumerate(PLAN_STEPS, start=1)
    ]


async def _current_status(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
) -> RunStatus | None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        return run.status if run is not None else None


async def _publish_event(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    run_id: uuid.UUID,
    event_type: str,
    *,
    tool_name: str | None = None,
    message: str | None = None,
    payload: Mapping[str, Any] | None = None,
) -> None:
    """Tulis satu event dalam transaksi sendiri lalu siarkan; kegagalan tidak menghentikan."""
    try:
        async with session_factory() as session:
            await append_event(
                session,
                broker,
                run_id,
                event_type,
                tool_name=tool_name,
                message=message,
                payload=payload,
            )
    except Exception:  # noqa: BLE001 - event pelacakan tidak boleh menggagalkan run
        logger.warning("Event %s gagal ditulis untuk run %s.", event_type, run_id)


async def _set_step(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    action: str,
    status: str,
) -> None:
    """Ubah status satu langkah rencana dan siarkan event ``plan``."""
    updated = [
        {**step, "status": status} if step["action"] == action else step for step in state.plan
    ]
    state.plan = updated
    async with session_factory() as session:
        run = await lock_run(session, state.run_id)
        run.plan = updated
        view = await record_event(
            session,
            run,
            "plan",
            payload={"step": STEP_NUMBERS[action], "status": status},
        )
        await session.commit()
    broker.publish(state.run_id, view)


async def _close_completed_plan(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    run_id: uuid.UUID,
) -> None:
    """Tutup langkah tersisa setelah run selesai dan siarkan rencana final."""
    async with session_factory() as session:
        run = await lock_run(session, run_id)
        if run.status != RunStatus.COMPLETED:
            return
        plan = run.plan or []
        updated = [
            {**step, "status": "done"} if step.get("status") in {"pending", "running"} else step
            for step in plan
        ]
        if updated == plan:
            return
        run.plan = updated
        view = await record_event(session, run, "plan", payload={"plan": updated})
        await session.commit()
    broker.publish(run_id, view)


async def _claim_queued_run(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    run_id: uuid.UUID,
    moment: datetime,
) -> dict[str, Any] | None:
    """Klaim run ``queued`` menjadi ``running`` di bawah kunci baris."""
    async with session_factory() as session:
        run = await lock_run(session, run_id)
        if run.status != RunStatus.QUEUED:
            return None
        plan = initial_plan()
        run.status = RunStatus.RUNNING
        run.started_at = moment
        run.finished_at = None
        run.error_code = None
        run.error_message = None
        run.plan = plan
        view = await record_event(
            session,
            run,
            "status",
            message="Agen mulai memeriksa proposal.",
            payload={"status": RunStatus.RUNNING.value},
            now=moment,
        )
        await session.commit()
        project_id = run.project_id
    broker.publish(run_id, view)
    return {"project_id": project_id, "plan": plan}


async def _draft_document(session: AsyncSession, run: Run) -> Document | None:
    if run.base_document_id is not None:
        return await session.get(Document, run.base_document_id)
    return await session.scalar(
        sa.select(Document)
        .where(Document.project_id == run.project_id, Document.kind == DocumentKind.DRAFT)
        .order_by(Document.created_at.desc(), Document.id.desc())
        .limit(1)
    )


async def _latest_guide(session: AsyncSession, project_id: uuid.UUID) -> Document | None:
    return await session.scalar(
        sa.select(Document)
        .where(Document.project_id == project_id, Document.kind == DocumentKind.GUIDE)
        .order_by(Document.created_at.desc(), Document.id.desc())
        .limit(1)
    )


def _project_meta(project: Project, guide: Document | None) -> dict[str, Any]:
    year = (
        as_utc(project.deadline_at).astimezone(WIB).year
        if project.deadline_at
        else (datetime.now(UTC).astimezone(WIB).year)
    )
    return {
        "scheme_code": project.scheme_code,
        "institution": project.institution,
        "proposal_type": project.proposal_type.value,
        "year": year,
        "guide_document_id": str(guide.id) if guide is not None else None,
    }


async def _load_state(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    project_id: uuid.UUID,
    plan: list[dict[str, Any]],
) -> WorkerState:
    """Muat dan validasi proyek, persetujuan data, draf, serta ruleset."""
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise WorkerFailure("INTERNAL", "Run tidak ditemukan.")
        project = await session.get(Project, run.project_id)
        if project is None:
            raise WorkerFailure("INTERNAL", "Proyek tidak ditemukan.")
        _require_consent(project)
        draft = await _draft_document(session, run)
        if draft is None:
            raise WorkerFailure("DOCUMENT_NOT_FOUND", "Dokumen draf tidak ditemukan.")
        guide = await _latest_guide(session, project.id)
        rules = await _validated_rules(session, run)
        return WorkerState(
            run_id=run.id,
            project_id=project_id,
            plan=plan,
            draft_id=draft.id,
            storage_key=draft.storage_key,
            document_format=_format_hint(draft.storage_key),
            project_meta=_project_meta(project, guide),
            ruleset_id=run.ruleset_id,
            rules=rules,
        )


def _require_consent(project: Project) -> None:
    if project.data_consent_at is None:
        raise WorkerFailure(
            "POLICY_VIOLATION",
            "Persetujuan pemrosesan data belum diberikan.",
        )


async def _validated_rules(session: AsyncSession, run: Run) -> list[Any]:
    if run.ruleset_id is None:
        return []
    rules = await load_rules(session, run.ruleset_id)
    if not rules:
        raise WorkerFailure("RULESET_NOT_FOUND", "Ruleset tidak ditemukan.")
    return rules


def _format_hint(storage_key: str) -> str:
    suffix = Path(storage_key).suffix.casefold()
    return "pdf" if suffix == ".pdf" else "docx"


async def _load_rules_for(
    session_factory: async_sessionmaker[AsyncSession],
    ruleset_id: uuid.UUID,
) -> list[Any]:
    async with session_factory() as session:
        return await load_rules(session, ruleset_id)


def _require_ok(envelope: Mapping[str, Any]) -> dict[str, Any]:
    if envelope.get("ok"):
        return envelope.get("data") or {}
    error = envelope.get("error") or {}
    raise WorkerFailure(
        str(error.get("code") or "INTERNAL"),
        str(error.get("message") or "Langkah pemeriksaan gagal."),
    )


async def _finish_tool(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    tool: str,
    message: str,
    payload: Mapping[str, Any],
) -> None:
    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "tool_result",
        tool_name=tool,
        message=message,
        payload=payload,
    )


def _guide_resolver(storage_root: str | Path | None) -> Any:
    def resolve(document: Document) -> Path:
        return resolve_storage_path(document.storage_key, storage_root)

    return resolve


async def _ensure_ruleset(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    storage_root: str | Path | None,
) -> None:
    """Pilih ruleset tersimpan atau bangun dari panduan proyek."""
    await _set_step(session_factory, broker, state, "ensure_ruleset", "running")
    if state.ruleset_id is not None:
        await _set_step(session_factory, broker, state, "ensure_ruleset", "skipped")
        return
    await _build_checklist_step(session_factory, broker, state, storage_root)
    await _set_step(session_factory, broker, state, "ensure_ruleset", "done")


async def _build_checklist_step(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    storage_root: str | Path | None,
) -> None:
    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "tool_call",
        tool_name=TOOL_CHECKLIST,
        message="Menyiapkan pustaka aturan.",
        payload={"status": "running"},
    )
    started = time.perf_counter()
    async with session_factory() as session:
        envelope = await build_checklist(
            session,
            dict(state.project_meta),
            resolve_guide=_guide_resolver(storage_root),
        )
    data = _require_ok(envelope)
    ruleset = data.get("ruleset") or {}
    state.ruleset_id = uuid.UUID(str(ruleset["id"]))
    state.rules = await _load_rules_for(session_factory, state.ruleset_id)
    cache_hit = bool(ruleset.get("cache_hit"))
    await _save_ruleset_id(session_factory, state.run_id, state.ruleset_id)
    await _finish_tool(
        session_factory,
        broker,
        state,
        TOOL_CHECKLIST,
        "Pustaka aturan siap.",
        {
            "status": "ok",
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "ruleset_id": str(state.ruleset_id),
            "rules": len(data.get("rules") or []),
            "cache_hit": cache_hit,
        },
    )
    if cache_hit:
        await _set_step(session_factory, broker, state, "ensure_ruleset", "skipped")


async def _save_ruleset_id(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    ruleset_id: uuid.UUID,
) -> None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is not None:
            run.ruleset_id = ruleset_id
            await session.commit()


async def _read_and_measure(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    storage_root: str | Path | None,
) -> None:
    """Baca struktur draf lalu ukur formatnya."""
    await _set_step(session_factory, broker, state, "read_and_measure", "running")
    path = resolve_storage_path(state.storage_key, storage_root)

    def resolve(_document_id: str) -> Path:
        return path

    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "tool_call",
        tool_name=TOOL_READ,
        message="Membaca struktur naskah.",
        payload={"status": "running"},
    )
    started = time.perf_counter()
    async with session_factory() as session:
        envelope = await read_document(str(state.draft_id), session, resolve)
    read_data = _require_ok(envelope)
    await _finish_tool(
        session_factory,
        broker,
        state,
        TOOL_READ,
        "Struktur naskah terbaca.",
        {
            "status": "ok",
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "format": read_data.get("format"),
            "pages": read_data.get("page_count"),
            "sections": len(read_data.get("sections") or []),
        },
    )
    await _measure(session_factory, broker, state, resolve)
    await _set_step(session_factory, broker, state, "read_and_measure", "done")


async def _measure(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    resolve: Any,
) -> None:
    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "tool_call",
        tool_name=TOOL_MEASURE,
        message="Mengukur margin, huruf, dan spasi.",
        payload={"status": "running"},
    )
    started = time.perf_counter()
    envelope = await asyncio.to_thread(measure_format, str(state.draft_id), resolve)
    data = _require_ok(envelope)
    state.measurements = data
    await _finish_tool(
        session_factory,
        broker,
        state,
        TOOL_MEASURE,
        "Pengukuran format selesai.",
        {
            "status": "ok",
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "format": data.get("format"),
            "confidence": data.get("overall_confidence"),
            "pages": data.get("page_count"),
            "eta_seconds": 0,
        },
    )


def _rule_by_code(rules: list[Any], code: str) -> Any | None:
    for rule in rules:
        if str(getattr(rule, "code", "")).upper() == code.upper():
            return rule
    return None


def _guide_page_for(rules: list[Any], codes: tuple[str, ...]) -> int | None:
    for code in codes:
        rule = _rule_by_code(rules, code)
        if rule is not None and isinstance(rule.guide_page, int):
            return rule.guide_page
    return None


def _style_from_rules(rules: list[Any]) -> str:
    rule = _rule_by_code(rules, "CITATION_STYLE")
    if rule is None:
        return "auto"
    params = rule.params if isinstance(rule.params, dict) else {}
    style = str(params.get("style", "auto")).casefold()
    return style if style in {"apa", "ieee", "auto"} else "auto"


def _draft_page(document_format: str, page: Any) -> int | None:
    if document_format != "pdf":
        return None
    if isinstance(page, int) and page >= 1:
        return page
    return 1


def _citation_findings(state: WorkerState) -> list[dict[str, Any]]:
    rules = state.rules
    result: list[dict[str, Any]] = []
    if state.unmatched:
        first = state.unmatched[0]
        raw = str(first.get("raw") or "")
        result.append(
            {
                "code": "SITASI_TANPA_RUJUKAN",
                "title": f"{len(state.unmatched)} sitasi tidak memiliki entri daftar pustaka",
                "description": "Sebagian sitasi di badan naskah tidak cocok dengan entri pustaka.",
                "severity": Severity.PENGGUGUR.value,
                "confidence": Confidence.PASTI.value,
                "evidence": {
                    "guide_page": _guide_page_for(rules, REFERENCE_RULE_CODES),
                    "draft_page": _draft_page(state.document_format, first.get("page")),
                    "draft_locator": {
                        "section": 0,
                        "paragraph": int(first.get("paragraph_index") or 0),
                        "char": 0,
                    },
                    "excerpt": raw[:MAX_EXCERPT],
                },
                "proposal": None,
            }
        )
    if state.uncited:
        first = state.uncited[0]
        raw = str(first.get("raw") or "")
        result.append(
            {
                "code": "SITASI_TANPA_KUTIPAN",
                "title": f"{len(state.uncited)} referensi tidak dikutip di badan naskah",
                "description": "Sebagian entri pustaka belum tampak dikutip di badan naskah.",
                "severity": Severity.CATATAN.value,
                "confidence": Confidence.PASTI.value,
                "evidence": {
                    "guide_page": _guide_page_for(rules, REFERENCE_RULE_CODES),
                    "draft_page": None,
                    "draft_locator": {"section": 0, "paragraph": 0, "char": 0},
                    "excerpt": raw[:MAX_EXCERPT],
                },
                "proposal": None,
            }
        )
    return result


def _min_references_finding(state: WorkerState) -> dict[str, Any] | None:
    """Temuan MIN_REFERENCES bila daftar pustaka terdeteksi kurang dari batas."""
    rule = _rule_by_code(state.rules, "MIN_REFERENCES")
    if rule is None:
        return None
    params = rule.params if isinstance(rule.params, dict) else {}
    minimum = params.get("min", params.get("min_references"))
    if not isinstance(minimum, int) or isinstance(minimum, bool):
        return None
    count = len(state.bibliography)
    if count >= minimum:
        return None
    message = f"Daftar pustaka berisi {count} entri; minimal {minimum}."
    return {
        "code": "MIN_REFERENCES",
        "title": f"Rujukan kurang dari {minimum}",
        "description": message,
        "severity": rule.severity.value,
        "confidence": Confidence.PASTI.value,
        "evidence": {
            "guide_page": rule.guide_page,
            "draft_page": None,
            "draft_locator": {"section": 0, "paragraph": 0, "char": 0},
            "excerpt": message,
        },
        "proposal": None,
    }


async def _run_checks(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    storage_root: str | Path | None,
) -> None:
    """Jalankan pemeriksaan kepatuhan, sitasi, dan angka."""
    await _set_step(session_factory, broker, state, "run_deterministic_checks", "running")
    path = resolve_storage_path(state.storage_key, storage_root)

    def resolve(_document_id: str) -> Path:
        return path

    await _check_compliance_step(session_factory, broker, state, resolve)
    await _crosscheck_step(session_factory, broker, state, resolve)
    extra = _min_references_finding(state)
    if extra is not None:
        state.findings.append(extra)
    await _check_numbers_step(session_factory, broker, state, resolve)
    state.findings = _dedupe_findings(state.findings)
    await _set_step(session_factory, broker, state, "run_deterministic_checks", "done")


async def _check_compliance_step(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    resolve: Any,
) -> None:
    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "tool_call",
        tool_name=TOOL_COMPLIANCE,
        message="Memeriksa kepatuhan format dan bagian.",
        payload={"status": "running"},
    )
    started = time.perf_counter()
    async with session_factory() as session:
        envelope = await check_compliance(
            str(state.draft_id),
            str(state.ruleset_id),
            session,
            resolve,
            measurements=state.measurements,
        )
    data = _require_ok(envelope)
    found = list(data.get("findings") or [])
    state.findings.extend(item for item in found if isinstance(item, dict))
    await _finish_tool(
        session_factory,
        broker,
        state,
        TOOL_COMPLIANCE,
        "Pemeriksaan kepatuhan selesai.",
        {
            "status": "ok",
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "findings": len(found),
            "checked_rules": int(data.get("checked_rules") or 0),
        },
    )


async def _crosscheck_step(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    resolve: Any,
) -> None:
    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "tool_call",
        tool_name=TOOL_CITATIONS,
        message="Memeriksa lintas-cek kutipan dan daftar pustaka.",
        payload={"status": "running"},
    )
    started = time.perf_counter()
    style = _style_from_rules(state.rules)
    envelope = await asyncio.to_thread(crosscheck_citations, str(state.draft_id), style, resolve)
    data = _require_ok(envelope)
    state.citation_style = str(data.get("style") or style)
    state.bibliography = list(data.get("bibliography") or [])
    state.unmatched = list(data.get("unmatched_citations") or [])
    state.uncited = list(data.get("uncited_references") or [])
    state.findings.extend(_citation_findings(state))
    await _finish_tool(
        session_factory,
        broker,
        state,
        TOOL_CITATIONS,
        "Lintas-cek sitasi selesai.",
        {
            "status": "ok",
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "style": state.citation_style,
            "matched": len(data.get("matched") or []),
            "unmatched": len(state.unmatched),
            "uncited": len(state.uncited),
        },
    )


async def _check_numbers_step(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    resolve: Any,
) -> None:
    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "tool_call",
        tool_name=TOOL_NUMBERS,
        message="Memeriksa konsistensi angka dan anggaran.",
        payload={"status": "running"},
    )
    started = time.perf_counter()
    async with session_factory() as session:
        envelope = await check_numbers(
            str(state.draft_id),
            str(state.ruleset_id),
            session,
            resolve,
        )
    data = _require_ok(envelope)
    found = list(data.get("findings") or [])
    state.findings.extend(item for item in found if isinstance(item, dict))
    await _finish_tool(
        session_factory,
        broker,
        state,
        TOOL_NUMBERS,
        "Pemeriksaan angka selesai.",
        {
            "status": "ok",
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "findings": len(found),
        },
    )


def _dedupe_findings(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for item in findings:
        code = str(item.get("code") or "")
        if not code or code in seen:
            continue
        seen.add(code)
        unique.append(item)
    return unique


def _query_from_bibliography(item: Mapping[str, Any]) -> ReferenceQuery:
    authors = item.get("authors")
    author_text = ", ".join(str(name) for name in authors) if isinstance(authors, list) else None
    year = item.get("year")
    return ReferenceQuery(
        raw_text=str(item.get("raw") or ""),
        doi=str(item["doi"]) if item.get("doi") else None,
        title=str(item["title"]) if item.get("title") else None,
        authors=author_text,
        year=year if isinstance(year, int) else None,
        journal=None,
    )


async def _verify_one(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    project_id: uuid.UUID,
    run_id: uuid.UUID,
    query: ReferenceQuery,
    clients: tuple[Any, Any, Any],
    moment: datetime,
) -> VerificationOutcome:
    crossref, openalex, doaj = clients
    try:
        outcome = await verify_reference(
            query,
            crossref=crossref,
            openalex=openalex,
            doaj=doaj,
        )
    except Exception:  # noqa: BLE001 - satu referensi gagal tidak menghentikan alur
        outcome = VerificationOutcome(status=ReferenceStatus.REVIEW, attempts=())
    async with session_factory() as session:
        await save_outcome(
            session,
            project_id=project_id,
            run_id=run_id,
            reference=query,
            outcome=outcome,
            now=moment,
        )
        await session.commit()
    return outcome


async def _verify_references(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    clients: tuple[Any, Any, Any],
    moment: datetime,
) -> None:
    """Verifikasi daftar pustaka lewat rantai Crossref, OpenAlex, lalu DOAJ."""
    if not state.bibliography:
        await _set_step(session_factory, broker, state, "verify_references", "skipped")
        return
    await _set_step(session_factory, broker, state, "verify_references", "running")
    for tool, message in (
        (TOOL_CROSSREF, "Memeriksa daftar pustaka ke Crossref."),
        (TOOL_OPENALEX, "Melanjutkan pemeriksaan ke OpenAlex."),
        (TOOL_DOAJ, "Melanjutkan pemeriksaan ke DOAJ."),
    ):
        await _publish_event(
            session_factory,
            broker,
            state.run_id,
            "tool_call",
            tool_name=tool,
            message=message,
            payload={"status": "running"},
        )
    started = time.perf_counter()
    queries = [_query_from_bibliography(item) for item in state.bibliography]
    outcomes = [
        await _verify_one(
            session_factory,
            project_id=state.project_id,
            run_id=state.run_id,
            query=query,
            clients=clients,
            moment=moment,
        )
        for query in queries
    ]
    await _record_reference_results(
        session_factory,
        broker,
        state,
        queries,
        outcomes,
        round((time.perf_counter() - started) * 1000),
    )
    await _set_step(session_factory, broker, state, "verify_references", "done")


async def _record_reference_results(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    queries: list[ReferenceQuery],
    outcomes: list[VerificationOutcome],
    duration_ms: int,
) -> None:
    total = len(outcomes)
    state.retracted_queries = [
        query
        for query, outcome in zip(queries, outcomes, strict=True)
        if outcome.status == ReferenceStatus.PROBLEM
    ]
    if state.retracted_queries:
        state.findings.append(_retracted_finding(state, len(state.retracted_queries)))
    attempts = [attempt for item in outcomes for attempt in item.attempts]
    for tool, source in zip(
        (TOOL_CROSSREF, TOOL_OPENALEX, TOOL_DOAJ),
        ("crossref", "openalex", "doaj"),
        strict=True,
    ):
        source_attempts = [item for item in attempts if item.source.value == source]
        await _finish_tool(
            session_factory,
            broker,
            state,
            tool,
            "Pemeriksaan sumber metadata selesai.",
            {
                "status": "ok",
                "duration_ms": duration_ms,
                "checked_refs": total,
                "total_refs": total,
                "found": sum(1 for item in source_attempts if item.found),
                "errors": sum(1 for item in source_attempts if item.error_code),
                "progress": {"checked_refs": total, "total_refs": total},
                "eta_seconds": 0,
            },
        )


def _retracted_finding(state: WorkerState, count: int) -> dict[str, Any]:
    return {
        "code": "REFERENCE_RETRACTED",
        "title": f"{count} artikel ditarik oleh penerbit",
        "description": "Sebagian referensi ditandai ditarik oleh penerbit pada metadata.",
        "severity": Severity.PENGGUGUR.value,
        "confidence": Confidence.PASTI.value,
        "evidence": {
            "guide_page": _guide_page_for(state.rules, ("CITATION_TWO_WAY", "REFERENCE")),
            "draft_page": None,
            "draft_locator": {"section": 0, "paragraph": 0, "char": 0},
            "excerpt": "Artikel ditarik oleh penerbit.",
        },
        "proposal": None,
    }


def _safe_proposal(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    if str(value.get("action") or "") not in ALLOWED_PROPOSALS:
        return None
    try:
        return validate_edit_payload(value)
    except InvalidEditPayload:
        return None


def _finding_row(
    state: WorkerState,
    item: Mapping[str, Any],
    moment: datetime,
    index: int,
) -> Finding:
    evidence = item.get("evidence")
    payload = {
        "guide_page": evidence.get("guide_page") if isinstance(evidence, dict) else None,
        "draft_page": evidence.get("draft_page") if isinstance(evidence, dict) else None,
        "draft_locator": evidence.get("draft_locator") if isinstance(evidence, dict) else None,
        "excerpt": evidence.get("excerpt") if isinstance(evidence, dict) else None,
    }
    severity = str(item.get("severity") or Severity.CATATAN.value)
    if severity not in {member.value for member in Severity}:
        severity = Severity.CATATAN.value
    confidence = str(item.get("confidence") or Confidence.PASTI.value)
    if confidence not in {member.value for member in Confidence}:
        confidence = Confidence.PASTI.value
    return Finding(
        id=uuid.uuid4(),
        run_id=state.run_id,
        code=str(item["code"])[:64],
        title=str(item.get("title") or item["code"])[:200],
        description=str(item.get("description") or "") or str(item["code"]),
        severity=Severity(severity),
        confidence=Confidence(confidence),
        evidence=payload,
        status=FindingStatus.OPEN,
        proposal=_safe_proposal(item.get("proposal")),
        created_at=moment,
        updated_at=moment,
    )


def _draft_from_row(row: Finding) -> FindingDraft:
    evidence = row.evidence if isinstance(row.evidence, dict) else {}
    locator = evidence.get("draft_locator")
    proposal = row.proposal if isinstance(row.proposal, dict) else None
    return FindingDraft(
        code=row.code,
        title=row.title,
        description=row.description,
        severity=row.severity.value,
        confidence=row.confidence.value,
        evidence=Evidence(
            guide_page=evidence.get("guide_page"),
            draft_page=evidence.get("draft_page"),
            draft_locator=locator if isinstance(locator, dict) else None,
            excerpt=str(evidence.get("excerpt") or ""),
        ),
        proposal=(
            Proposal(
                action=str(proposal.get("action")),
                params=dict(proposal.get("params") or {}),
            )
            if proposal
            else None
        ),
    )


async def _persist_findings(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    moment: datetime,
) -> list[FindingDraft]:
    """Simpan temuan ke basis data dan siarkan event ``finding``."""
    rows = [_finding_row(state, item, moment, index) for index, item in enumerate(state.findings)]
    async with session_factory() as session:
        session.add_all(rows)
        await session.commit()
    for row in rows:
        await _publish_event(
            session_factory,
            broker,
            state.run_id,
            "finding",
            message=f"Temuan: {row.title}"[:MAX_MESSAGE],
            payload={"code": row.code, "severity": row.severity.value},
        )
    return [_draft_from_row(row) for row in rows]


async def _triage(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    moment: datetime,
) -> None:
    """Simpan temuan lalu hitung skor kesiapan dan status proyek."""
    await _set_step(session_factory, broker, state, "triage_and_score", "running")
    drafts = await _persist_findings(session_factory, broker, state, moment)
    await persist_triage_scores(state.run_id, drafts, session_factory)
    await _set_step(session_factory, broker, state, "triage_and_score", "done")


async def _replace_findings(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    clients: tuple[Any, Any, Any],
) -> None:
    """Cari pengganti hanya bila ada penggugur yang terkait referensi."""
    related = state.retracted_queries
    if not related:
        await _set_step(session_factory, broker, state, "find_replacement", "skipped")
        return
    await _set_step(session_factory, broker, state, "find_replacement", "running")
    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "tool_call",
        tool_name=TOOL_REPLACEMENT,
        message="Mencari referensi pengganti yang terverifikasi ada.",
        payload={"status": "running"},
    )
    started = time.perf_counter()
    async with session_factory() as session:
        reference_ids = list(
            await session.scalars(
                sa.select(Reference.id)
                .where(
                    Reference.project_id == state.project_id,
                    Reference.status == ReferenceStatus.PROBLEM,
                )
                .order_by(Reference.created_at, Reference.id)
            )
        )
    candidates = 0
    for reference_id in reference_ids:
        envelope = await find_replacement(
            {"reference_id": str(reference_id), "reason": "retracted"},
            session_factory=session_factory,
            crossref=clients[0],
            openalex=clients[1],
        )
        if envelope.get("ok"):
            candidates += len((envelope.get("data") or {}).get("candidates") or [])
    await _finish_tool(
        session_factory,
        broker,
        state,
        TOOL_REPLACEMENT,
        "Pencarian referensi pengganti selesai.",
        {
            "status": "ok",
            "duration_ms": round((time.perf_counter() - started) * 1000),
            "candidates": candidates,
            "none_found": candidates == 0,
        },
    )
    await _set_step(session_factory, broker, state, "find_replacement", "done")


async def _finish_examination(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    graph: Any,
    state: WorkerState,
) -> None:
    """Jalankan fase akhir graf sampai selesai tanpa jeda persetujuan."""
    await _set_step(session_factory, broker, state, "build_proposals", "running")
    await _set_step(session_factory, broker, state, "final_approval", "running")
    await _publish_event(
        session_factory,
        broker,
        state.run_id,
        "status",
        message="Pemeriksaan selesai; menyusun usulan perbaikan.",
        payload={"status": RunStatus.RUNNING.value},
    )
    try:
        await graph.ainvoke({"run_id": str(state.run_id)}, graph_config(state.run_id))
    except Exception as error:
        logger.error(
            "Fase akhir pemeriksaan gagal untuk run %s: %s.",
            state.run_id,
            type(error).__name__,
        )
        if await _current_status(session_factory, state.run_id) not in TERMINAL_RUN_STATUSES:
            raise
    await _close_completed_plan(session_factory, broker, state.run_id)


async def _execute_pipeline(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    state: WorkerState,
    *,
    graph: Any,
    clients: tuple[Any, Any, Any],
    storage_root: str | Path | None,
    moment: datetime,
) -> None:
    await _ensure_ruleset(session_factory, broker, state, storage_root)
    await _read_and_measure(session_factory, broker, state, storage_root)
    await _run_checks(session_factory, broker, state, storage_root)
    await _verify_references(session_factory, broker, state, clients, moment)
    await _triage(session_factory, broker, state, moment)
    await _replace_findings(session_factory, broker, state, clients)
    await _finish_examination(session_factory, broker, graph, state)


async def _fail_run(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    run_id: uuid.UUID,
    code: str,
    message: str,
    moment: datetime,
) -> None:
    """Tandai run gagal beserta event dan audit aman."""
    async with session_factory() as session:
        run = await lock_run(session, run_id)
        if run.status in TERMINAL_RUN_STATUSES:
            return
        run.status = RunStatus.FAILED
        run.error_code = code[:40]
        run.error_message = message[:MAX_MESSAGE]
        run.finished_at = moment
        project = await session.get(Project, run.project_id)
        if project is not None and project.status == ProjectStatus.CHECKING:
            count = await session.scalar(
                sa.select(sa.func.count()).select_from(Finding).where(Finding.run_id == run.id)
            )
            project.status = ProjectStatus.NEEDS_REVISION if count else ProjectStatus.DRAFT
        error_view = await record_event(
            session,
            run,
            "error",
            message="Pemeriksaan gagal.",
            payload={"code": code},
            now=moment,
        )
        status_view = await record_event(
            session,
            run,
            "status",
            message="Pemeriksaan gagal.",
            payload={"status": RunStatus.FAILED.value},
            now=moment,
        )
        record_audit(
            session,
            project_id=run.project_id,
            action="run.failed",
            target_type="run",
            target_id=run.id,
            actor_id=None,
            run_id=run.id,
            metadata={"run_id": str(run.id), "error_code": code},
            now=moment,
        )
        await session.commit()
    broker.publish(run_id, error_view)
    broker.publish(run_id, status_view)


def _build_clients(
    settings: Settings | None,
    crossref: Any,
    openalex: Any,
    doaj: Any,
) -> tuple[tuple[Any, Any, Any], list[Any]]:
    if crossref is not None and openalex is not None and doaj is not None:
        return (crossref, openalex, doaj), []
    resolved = settings or load_settings()
    cache = build_default_cache(resolved.metadata_cache_dir or None)
    owned: list[Any] = []
    if crossref is None:
        crossref = build_crossref_client(resolved)
        owned.append(crossref)
    if openalex is None:
        openalex = OpenAlexClient(
            mailto=resolved.openalex_mailto,
            api_key=resolved.openalex_api_key or None,
            cache=cache,
        )
        owned.append(openalex)
    if doaj is None:
        doaj = DoajClient(cache=cache)
        owned.append(doaj)
    return (crossref, openalex, doaj), owned


async def _close_clients(clients: list[Any]) -> None:
    for client in clients:
        try:
            await client.aclose()
        except Exception:  # noqa: BLE001 - penutupan klien tidak boleh menggagalkan shutdown
            logger.warning("Klien metadata gagal ditutup.")


async def process_run(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID | str,
    *,
    graph: Any = None,
    broker: RunEventBroker | None = None,
    storage_root: str | Path | None = None,
    crossref: Any = None,
    openalex: Any = None,
    doaj: Any = None,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> RunStatus | None:
    """Proses satu run ``queued`` sampai mencapai status terminal."""
    run_uuid = uuid.UUID(str(run_id))
    moment = now or datetime.now(UTC)
    active_broker = broker or RunEventBroker()
    clients, owned = _build_clients(settings, crossref, openalex, doaj)
    try:
        claimed = await _claim_queued_run(session_factory, active_broker, run_uuid, moment)
        if claimed is None:
            return await _current_status(session_factory, run_uuid)
        agent_graph = graph or build_agent_graph(
            session_factory,
            storage_root=str(storage_root) if storage_root else None,
            settings=settings,
        )
        state = await _load_state(
            session_factory,
            run_uuid,
            claimed["project_id"],
            claimed["plan"],
        )
        await _execute_pipeline(
            session_factory,
            active_broker,
            state,
            graph=agent_graph,
            clients=clients,
            storage_root=storage_root,
            moment=moment,
        )
    except WorkerFailure as failure:
        await _fail_run(
            session_factory,
            active_broker,
            run_uuid,
            failure.code,
            failure.message,
            moment,
        )
    except Exception as error:  # noqa: BLE001 - worker harus menandai run gagal, bukan mati
        logger.error("Run %s gagal karena %s.", run_uuid, type(error).__name__)
        await _fail_run(
            session_factory,
            active_broker,
            run_uuid,
            "INTERNAL",
            "Pemeriksaan gagal karena kesalahan internal.",
            moment,
        )
    finally:
        await _close_clients(owned)
    return await _current_status(session_factory, run_uuid)


async def process_next_queued_run(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    graph: Any = None,
    broker: RunEventBroker | None = None,
    storage_root: str | Path | None = None,
    crossref: Any = None,
    openalex: Any = None,
    doaj: Any = None,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> uuid.UUID | None:
    """Ambil dan proses satu run ``queued`` paling lama; ``None`` bila kosong."""
    async with session_factory() as session:
        run_id = await session.scalar(
            sa.select(Run.id)
            .where(Run.status == RunStatus.QUEUED)
            .order_by(Run.created_at, Run.id)
            .limit(1)
        )
    if run_id is None:
        return None
    await process_run(
        session_factory,
        run_id,
        graph=graph,
        broker=broker,
        storage_root=storage_root,
        crossref=crossref,
        openalex=openalex,
        doaj=doaj,
        settings=settings,
        now=now,
    )
    return run_id


async def worker_loop(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    graph: Any,
    broker: RunEventBroker,
    storage_root: str | Path | None = None,
    crossref: Any = None,
    openalex: Any = None,
    doaj: Any = None,
    settings: Settings | None = None,
    poll_seconds: float = WORKER_POLL_SECONDS,
) -> None:
    """Putaran worker latar; berhenti saat tugas dibatalkan."""
    while True:
        try:
            while True:
                processed = await process_next_queued_run(
                    session_factory,
                    graph=graph,
                    broker=broker,
                    storage_root=storage_root,
                    crossref=crossref,
                    openalex=openalex,
                    doaj=doaj,
                    settings=settings,
                )
                if processed is None:
                    break
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - worker tidak boleh mati karena satu putaran
            logger.error("Putaran worker gagal.")
        await asyncio.sleep(poll_seconds)


__all__ = [
    "PLAN_STEPS",
    "WorkerFailure",
    "WorkerState",
    "initial_plan",
    "process_next_queued_run",
    "process_run",
    "worker_loop",
]
