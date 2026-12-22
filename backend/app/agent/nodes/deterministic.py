"""Node pipeline deterministik run tanpa model AI.

Merangkai ``ensure_ruleset`` -> ``read_and_measure`` -> pemeriksaan
``check_compliance``, ``crosscheck_citations``, dan ``check_numbers``. Keluaran
pemeriksaan disimpan ke tabel ``findings``; event ``tool_call``/``tool_result``
dan ``finding`` dicatat agar Ruang Kerja menampilkan aktivitas agen. Seluruh
fungsi murni terhadap berkas dan basis data: tanpa jaringan, tanpa model AI.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Document, DocumentKind, Project, Run, RunStatus
from app.services.finding_store import (
    citation_finding_items,
    compliance_finding_items,
    number_finding_items,
    persist_findings,
)
from app.services.rulesets import load_rules
from app.services.run_events import record_event
from app.services.run_view import WIB, as_utc
from app.services.storage import resolve_storage_path
from app.tools.build_checklist import build_checklist
from app.tools.check_compliance import check_compliance
from app.tools.check_numbers import check_numbers
from app.tools.crosscheck_citations import crosscheck_citations
from app.tools.measure_format import measure_format
from app.tools.read_document import read_document

logger = logging.getLogger("telisik.agent.deterministic")
READ_DOCUMENT = "read_document"
MEASURE_FORMAT = "measure_format"
BUILD_CHECKLIST = "build_checklist"
CHECK_COMPLIANCE = "check_compliance"
CHECK_NUMBERS = "check_numbers"
CROSSCHECK_CITATIONS = "crosscheck_citations"
CITATION_RULE_CODE = "CITATION_TWO_WAY"
DOCUMENT_RESOLVER = Callable[[str], Path]


def _uuid(value: str | uuid.UUID) -> uuid.UUID:
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


def _mark_plan_step(run: Run, action: str, status: str) -> bool:
    """Tandai satu langkah rencana kerja; kembalikan ``True`` bila status berubah.

    Rencana adalah sumber kebenaran status langkah di Ruang Kerja. Alat yang
    benar-benar dijalankan wajib ditandai ``done`` agar tidak tampak "Dilewati".
    """
    if not run.plan:
        return False
    updated: list[dict[str, Any]] = []
    changed = False
    for step in run.plan:
        if step.get("action") == action and step.get("status") != status:
            updated.append({**step, "status": status})
            changed = True
        else:
            updated.append(step)
    if changed:
        run.plan = updated
    return changed


async def _record_plan_change(
    session: AsyncSession,
    run: Run,
) -> None:
    """Pancarkan event ``plan`` bila rencana baru saja berubah (pemanggil commit)."""
    await record_event(
        session,
        run,
        "plan",
        message="Rencana kerja diperbarui.",
        payload={"plan": run.plan},
    )


async def _mark_run_running(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
) -> None:
    """Tandai run ``running`` sekali saat pipeline dimulai (dipanggil node pertama).

    Hanya transisi dari ``queued`` yang mencatat event status agar tidak ada
    event ``running`` ganda saat node berikutnya melanjutkan run yang sama.
    """
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        if run.status != RunStatus.QUEUED:
            return
        run.status = RunStatus.RUNNING
        if run.started_at is None:
            run.started_at = datetime.now(UTC)
        await record_event(
            session,
            run,
            "status",
            message="Pemeriksaan dimulai.",
            payload={"status": RunStatus.RUNNING.value},
        )
        await session.commit()


async def _load_check_context(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
) -> dict[str, Any]:
    """Muat konteks pemeriksaan: draf, ruleset, gaya sitasi, dan halaman panduan."""
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        project = await session.get(Project, run.project_id)
        if project is None:
            raise LookupError("Proyek tidak ditemukan.")
        document = (
            await session.get(Document, run.base_document_id)
            if run.base_document_id is not None
            else None
        )
        if document is None:
            raise LookupError("Dokumen draf pemeriksaan tidak ditemukan.")
        rules = await load_rules(session, run.ruleset_id) if run.ruleset_id else []
        guide_page = next(
            (rule.guide_page for rule in rules if rule.code == CITATION_RULE_CODE),
            None,
        )
        return {
            "run_id": run.id,
            "project_id": run.project_id,
            "document_id": str(document.id),
            "storage_key": document.storage_key,
            "ruleset_id": run.ruleset_id,
            "citation_style": project.citation_style.value,
            "guide_page": guide_page,
        }


async def _tool_call(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    tool_name: str,
    message: str,
) -> None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        await record_event(
            session,
            run,
            "tool_call",
            tool_name=tool_name,
            message=message,
            payload={"status": "running"},
        )
        if _mark_plan_step(run, tool_name, "running"):
            await _record_plan_change(session, run)
        await session.commit()


def _result_payload(
    result: dict[str, Any],
    *,
    findings: int = 0,
    progress: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "status": "done" if result.get("ok") else "error",
        "duration_ms": (result.get("meta") or {}).get("duration_ms"),
        "findings": findings,
    }
    if progress is not None:
        payload["progress"] = progress
    return payload


async def _finish_tool(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    tool_name: str,
    result: dict[str, Any],
    *,
    items: list[dict[str, Any]] | None = None,
    progress: dict[str, Any] | None = None,
) -> int:
    """Catat hasil alat dan temuan yang baru tersimpan."""
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        created: list[Any] = []
        if result.get("ok") and items:
            created = await persist_findings(session, run_id, items)
        payload = _result_payload(
            result,
            findings=len(created),
            progress=progress,
        )
        await record_event(
            session,
            run,
            "tool_result",
            tool_name=tool_name,
            message=(
                "Pemeriksaan selesai." if result.get("ok") else "Pemeriksaan gagal dijalankan."
            ),
            payload=payload,
        )
        for finding in created:
            await record_event(
                session,
                run,
                "finding",
                tool_name=tool_name,
                message="Temuan baru tercatat.",
                payload={
                    "code": finding.code,
                    "severity": finding.severity.value,
                    "confidence": finding.confidence.value,
                },
            )
        # Alat yang benar-benar dijalankan ditandai selesai; yang gagal dilewati.
        plan_status = "done" if result.get("ok") else "skipped"
        if _mark_plan_step(run, tool_name, plan_status):
            await _record_plan_change(session, run)
        await session.commit()
        return len(created)


async def _run_citations(
    session_factory: async_sessionmaker[AsyncSession],
    context: dict[str, Any],
    resolver: DOCUMENT_RESOLVER,
) -> int:
    run_id = context["run_id"]
    await _tool_call(
        session_factory,
        run_id,
        CROSSCHECK_CITATIONS,
        "Lintas-cek kutipan dan daftar pustaka.",
    )
    result = await asyncio.to_thread(
        crosscheck_citations,
        context["document_id"],
        context["citation_style"],
        resolver,
    )
    items: list[dict[str, Any]] = []
    if result.get("ok"):
        data = result.get("data") or {}
        items = citation_finding_items(data, guide_page=context["guide_page"])
        total = len(data.get("citations") or [])
        progress = {"checked_refs": total, "total_refs": total}
    else:
        progress = None
    return await _finish_tool(
        session_factory,
        run_id,
        CROSSCHECK_CITATIONS,
        result,
        items=items,
        progress=progress,
    )


async def _run_numbers(
    session_factory: async_sessionmaker[AsyncSession],
    context: dict[str, Any],
    resolver: DOCUMENT_RESOLVER,
) -> int:
    run_id = context["run_id"]
    if context["ruleset_id"] is None:
        logger.info("Pemeriksaan angka dilewati: ruleset_id kosong.")
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is not None and _mark_plan_step(run, CHECK_NUMBERS, "skipped"):
                await _record_plan_change(session, run)
                await session.commit()
        return 0
    await _tool_call(
        session_factory,
        run_id,
        CHECK_NUMBERS,
        "Memeriksa konsistensi angka proposal.",
    )
    async with session_factory() as session:
        result = await check_numbers(
            context["document_id"],
            str(context["ruleset_id"]),
            session,
            resolver,
        )
    items = number_finding_items(result.get("data") or {}) if result.get("ok") else []
    return await _finish_tool(
        session_factory,
        run_id,
        CHECK_NUMBERS,
        result,
        items=items,
    )


async def _latest_guide(
    session: AsyncSession,
    project_id: uuid.UUID,
) -> Document | None:
    """Dokumen panduan terbaru proyek; fallback saat ruleset belum dipilih."""
    return await session.scalar(
        sa.select(Document)
        .where(
            Document.project_id == project_id,
            Document.kind == DocumentKind.GUIDE,
        )
        .order_by(Document.created_at.desc(), Document.id.desc())
        .limit(1)
    )


async def _build_ruleset(
    session: AsyncSession,
    project: Project,
    storage_root: str | None,
) -> uuid.UUID | None:
    """Bangun/pilih ruleset dari panduan proyek lewat ``build_checklist``.

    Ekstraksi deterministik dari tabel aturan panduan; tanpa model AI. ``None``
    bila tidak ada panduan atau pembangunan gagal — pemanggil menandai langkah
    ``build_checklist`` sebagai ``skipped`` dengan jujur.
    """
    guide = await _latest_guide(session, project.id)
    if guide is None:
        return None
    payload = {
        "scheme_code": project.scheme_code,
        "institution": project.institution,
        "year": as_utc(project.deadline_at).astimezone(WIB).year,
        "proposal_type": project.proposal_type.value,
        "guide_document_id": str(guide.id),
        "force_refresh": False,
    }
    resolver = lambda document: resolve_storage_path(  # noqa: E731
        document.storage_key, storage_root
    )
    result = await build_checklist(session, payload, resolve_guide=resolver)
    if not result.get("ok"):
        error = result.get("error") or {}
        logger.info("build_checklist gagal membangun ruleset: %s", error.get("code"))
        return None
    ruleset = (result.get("data") or {}).get("ruleset") or {}
    ruleset_id = ruleset.get("id")
    return uuid.UUID(ruleset_id) if ruleset_id else None


async def ensure_ruleset(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str | uuid.UUID,
    *,
    storage_root: str | None = None,
) -> None:
    """Node pertama pipeline: mulai run dan pastikan ruleset tersedia.

    Ruleset yang sudah dipilih saat run dimulai (frontend mengirim ``ruleset_id``)
    langsung dipakai. Bila kosong, ``build_checklist`` membangun/memilih ruleset
    dari panduan proyek (ekstraksi tabel deterministik). Tanpa ruleset dan tanpa
    panduan, langkah ``build_checklist`` ditandai ``skipped``.
    """
    identifier = _uuid(run_id)
    await _mark_run_running(session_factory, identifier)
    async with session_factory() as session:
        run = await session.get(Run, identifier)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        project = await session.get(Project, run.project_id)
        if project is None:
            raise LookupError("Proyek tidak ditemukan.")
        if run.ruleset_id is None:
            run.ruleset_id = await _build_ruleset(session, project, storage_root)
        status = "done" if run.ruleset_id is not None else "skipped"
        if _mark_plan_step(run, BUILD_CHECKLIST, status):
            await _record_plan_change(session, run)
        await session.commit()


async def read_and_measure(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str | uuid.UUID,
    *,
    storage_root: str | None = None,
) -> dict[str, Any] | None:
    """Baca isi dokumen lalu ukur format; kembalikan pengukuran untuk kepatuhan."""
    identifier = _uuid(run_id)
    async with session_factory() as session:
        run = await session.get(Run, identifier)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        document = (
            await session.get(Document, run.base_document_id)
            if run.base_document_id is not None
            else None
        )
        if document is None:
            raise LookupError("Dokumen draf pemeriksaan tidak ditemukan.")
        document_id = str(document.id)
        storage_key = document.storage_key
    resolver = lambda doc_id: resolve_storage_path(  # noqa: E731
        storage_key, storage_root
    )

    await _tool_call(session_factory, identifier, READ_DOCUMENT, "Membaca isi dokumen proposal.")
    async with session_factory() as session:
        read_result = await read_document(document_id, session, resolver)
    await _finish_tool(session_factory, identifier, READ_DOCUMENT, read_result)

    await _tool_call(session_factory, identifier, MEASURE_FORMAT, "Mengukur format naskah.")
    measure_result = await asyncio.to_thread(measure_format, document_id, resolver)
    await _finish_tool(session_factory, identifier, MEASURE_FORMAT, measure_result)

    if measure_result.get("ok"):
        return measure_result.get("data") or {}
    return None


async def _run_compliance(
    session_factory: async_sessionmaker[AsyncSession],
    context: dict[str, Any],
    resolver: DOCUMENT_RESOLVER,
    measurements: dict[str, Any] | None,
) -> int:
    run_id = context["run_id"]
    if context["ruleset_id"] is None:
        logger.info("Pemeriksaan kepatuhan dilewati: ruleset_id kosong.")
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is not None and _mark_plan_step(run, CHECK_COMPLIANCE, "skipped"):
                await _record_plan_change(session, run)
                await session.commit()
        return 0
    await _tool_call(
        session_factory,
        run_id,
        CHECK_COMPLIANCE,
        "Memeriksa kepatuhan format terhadap panduan.",
    )
    async with session_factory() as session:
        result = await check_compliance(
            context["document_id"],
            str(context["ruleset_id"]),
            session,
            resolver,
            measurements=measurements,
        )
    items = compliance_finding_items(result.get("data") or {}) if result.get("ok") else []
    return await _finish_tool(
        session_factory,
        run_id,
        CHECK_COMPLIANCE,
        result,
        items=items,
    )


async def run_deterministic_checks(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str | uuid.UUID,
    *,
    storage_root: str | None = None,
    measurements: dict[str, Any] | None = None,
) -> int:
    """Jalankan kepatuhan + sitasi + angka; kembalikan jumlah temuan tersimpan."""
    identifier = _uuid(run_id)
    context = await _load_check_context(session_factory, identifier)
    resolver = lambda document_id: resolve_storage_path(  # noqa: E731
        context["storage_key"], storage_root
    )
    compliance = await _run_compliance(session_factory, context, resolver, measurements)
    citations = await _run_citations(session_factory, context, resolver)
    numbers = await _run_numbers(session_factory, context, resolver)
    return compliance + citations + numbers


__all__ = [
    "BUILD_CHECKLIST",
    "CHECK_COMPLIANCE",
    "CHECK_NUMBERS",
    "CROSSCHECK_CITATIONS",
    "MEASURE_FORMAT",
    "READ_DOCUMENT",
    "ensure_ruleset",
    "read_and_measure",
    "run_deterministic_checks",
]
