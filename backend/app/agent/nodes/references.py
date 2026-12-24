"""Node verifikasi referensi: langkah 7–9 (Crossref → OpenAlex → DOAJ).

Alur: turunkan ulang daftar pustaka lewat ``crosscheck_citations`` (mandiri
terhadap state), konversi ke ``ReferenceQuery``, jalankan rantai
``verify_reference`` memakai alat §6.7–6.9 lewat adaptor, lalu simpan hasil ke
tabel ``references``. Penandaan langkah 7–9 mengikuti sumber yang benar-benar
ditanya (D2); tanpa pustaka, langkah ditandai ``skipped`` dengan jujur.
"""

from __future__ import annotations

import asyncio
import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.nodes.deterministic import (
    _finish_tool,
    _load_check_context,
    _mark_plan_step,
    _record_plan_change,
    _tool_call,
)
from app.db.models import Run, VerifiedVia
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.openalex import OpenAlexClient
from app.services.reference_ingest import queries_from_bibliography
from app.services.reference_store import save_outcome
from app.services.reference_tools import build_source_clients
from app.services.reference_verification import ReferenceQuery, verify_reference
from app.services.storage import resolve_storage_path
from app.tools.crosscheck_citations import crosscheck_citations

logger = logging.getLogger("telisik.agent.references")

SOURCE_STEPS: tuple[tuple[VerifiedVia, str, str], ...] = (
    (VerifiedVia.CROSSREF, "query_crossref", "Menanyakan Crossref untuk referensi."),
    (VerifiedVia.OPENALEX, "query_openalex", "Menanyakan OpenAlex untuk referensi."),
    (VerifiedVia.DOAJ, "query_doaj", "Menanyakan DOAJ untuk referensi."),
)
NO_BIBLIOGRAPHY_REASON = "Tidak ada daftar pustaka yang dapat diekstrak dari dokumen"
CLIENTS_UNAVAILABLE_REASON = "Klien metadata tidak tersedia"
SOURCE_NOT_NEEDED_REASON = "Sumber tidak ditanya karena referensi sudah cocok di sumber sebelumnya"


def _uuid(value: str | uuid.UUID) -> uuid.UUID:
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


async def _bibliography_queries(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    *,
    storage_root: str | None,
) -> list[ReferenceQuery]:
    """Turunkan ulang daftar pustaka dari draf lewat ``crosscheck_citations``."""
    context = await _load_check_context(session_factory, run_id)
    resolver = lambda _document_id: resolve_storage_path(  # noqa: E731
        context["storage_key"], storage_root
    )
    result = await asyncio.to_thread(
        crosscheck_citations,
        context["document_id"],
        context["citation_style"],
        resolver,
    )
    if not result.get("ok"):
        return []
    data = result.get("data") or {}
    return queries_from_bibliography(data.get("bibliography") or [])


async def _mark_source_steps(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    stats: dict[VerifiedVia, dict[str, int]],
) -> None:
    """Tandai langkah 7–9 `done` bila sumber benar-benar ditanya, else `skipped`."""
    for source, action, message in SOURCE_STEPS:
        bucket = stats.get(source)
        if bucket is None:
            await _mark_step_skipped(
                session_factory,
                run_id,
                action,
                SOURCE_NOT_NEEDED_REASON,
            )
            continue
        await _tool_call(session_factory, run_id, action, message)
        await _finish_tool(
            session_factory,
            run_id,
            action,
            {"ok": True, "meta": {"duration_ms": int(bucket.get("latency_ms", 0))}},
            progress={
                "queried": bucket["queried"],
                "found": bucket["found"],
                "errors": bucket["errors"],
            },
        )


async def _mark_step_skipped(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    action: str,
    reason: str,
) -> None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        if _mark_plan_step(run, action, "skipped", skip_reason=reason):
            await _record_plan_change(session, run)
            await session.commit()


async def _skip_all_sources(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    reason: str,
) -> None:
    """Tandai langkah 7–9 ``skipped`` dengan alasan yang sama."""
    for _source, action, _message in SOURCE_STEPS:
        await _mark_step_skipped(session_factory, run_id, action, reason)


def _record_attempt_stats(
    stats: dict[VerifiedVia, dict[str, int]],
    source: VerifiedVia,
    *,
    found: bool,
    error_code: str | None,
    latency_ms: int | None,
) -> None:
    bucket = stats.setdefault(
        source,
        {"queried": 0, "found": 0, "errors": 0, "latency_ms": 0},
    )
    bucket["queried"] += 1
    bucket["found"] += int(found)
    bucket["errors"] += int(error_code is not None)
    bucket["latency_ms"] += int(latency_ms or 0)


async def verify_references(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str | uuid.UUID,
    *,
    crossref: CrossrefClient | None,
    openalex: OpenAlexClient | None,
    doaj: DoajClient | None,
    storage_root: str | None = None,
) -> int:
    """Verifikasi seluruh referensi draf; kembalikan jumlah referensi diproses."""
    identifier = _uuid(run_id)
    if crossref is None or openalex is None or doaj is None:
        await _skip_all_sources(
            session_factory,
            identifier,
            CLIENTS_UNAVAILABLE_REASON,
        )
        return 0
    context = await _load_check_context(session_factory, identifier)
    queries = await _bibliography_queries(
        session_factory,
        identifier,
        storage_root=storage_root,
    )
    if not queries:
        await _skip_all_sources(
            session_factory,
            identifier,
            NO_BIBLIOGRAPHY_REASON,
        )
        logger.info("Verifikasi referensi dilewati: daftar pustaka kosong.")
        return 0
    sources = build_source_clients(crossref=crossref, openalex=openalex, doaj=doaj)
    stats: dict[VerifiedVia, dict[str, int]] = {}

    for query in queries:
        outcome = await verify_reference(
            query,
            crossref=sources[VerifiedVia.CROSSREF],
            openalex=sources[VerifiedVia.OPENALEX],
            doaj=sources[VerifiedVia.DOAJ],
        )
        async with session_factory() as session:
            await save_outcome(
                session,
                project_id=context["project_id"],
                run_id=identifier,
                reference=query,
                outcome=outcome,
            )
            await session.commit()
        for attempt in outcome.attempts:
            _record_attempt_stats(
                stats,
                attempt.source,
                found=attempt.found,
                error_code=attempt.error_code,
                latency_ms=attempt.latency_ms,
            )

    await _mark_source_steps(session_factory, identifier, stats)
    logger.info("Verifikasi referensi selesai: %d referensi.", len(queries))
    return len(queries)


__all__ = [
    "CLIENTS_UNAVAILABLE_REASON",
    "NO_BIBLIOGRAPHY_REASON",
    "SOURCE_NOT_NEEDED_REASON",
    "SOURCE_STEPS",
    "verify_references",
]
