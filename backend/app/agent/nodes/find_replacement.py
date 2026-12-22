"""Node ``find_replacement``: usulan pengganti untuk referensi bermasalah.

Hanya berjalan bila proyek memiliki referensi berstatus ``problem`` (artikel
ditarik). Tanpa target, klien, atau saat alat gagal, langkah rencana ditandai
``skipped`` dengan jujur. Hasil alat disimpan sebagai usulan aditif pada baris
referensi; identitas dan status referensi tidak pernah diubah.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.nodes.deterministic import (
    _finish_tool,
    _mark_plan_step,
    _record_plan_change,
    _tool_call,
)
from app.db.models import Reference, ReferenceStatus, Run
from app.services.crossref import CrossrefClient
from app.services.openalex import OpenAlexClient
from app.services.run_events import record_event
from app.tools.find_replacement import find_replacement as run_find_replacement

logger = logging.getLogger("telisik.agent.replacement")
ACTION = "find_replacement"
SKIPPED_MESSAGE = "Pencarian pengganti terverifikasi dilewati."
SKIP_REASONS: dict[str, str] = {
    "no_problem_references": ("Tidak ada referensi bermasalah yang perlu dicari penggantinya"),
    "clients_unavailable": "Klien metadata tidak tersedia",
    "metadata_errors": "Pencarian pengganti gagal karena galat layanan metadata",
    "no_verified_candidates": ("Tidak ada kandidat pengganti terverifikasi ditemukan"),
}


def _uuid(value: str | uuid.UUID) -> uuid.UUID:
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


async def _problem_references(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
) -> list[uuid.UUID]:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        rows = await session.scalars(
            sa.select(Reference.id)
            .where(
                Reference.project_id == run.project_id,
                Reference.status == ReferenceStatus.PROBLEM,
            )
            .order_by(Reference.created_at, Reference.id)
        )
        return list(rows)


async def _mark_plan(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    status: str,
    *,
    skip_reason: str | None = None,
) -> None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        if _mark_plan_step(run, ACTION, status, skip_reason=skip_reason):
            await _record_plan_change(session, run)
            await session.commit()


async def _skip(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    reason: str,
) -> None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        await record_event(
            session,
            run,
            "tool_result",
            tool_name=ACTION,
            message=SKIPPED_MESSAGE,
            payload={"status": "skipped", "reason": reason},
        )
        skip_reason = SKIP_REASONS.get(reason, reason)
        if _mark_plan_step(run, ACTION, "skipped", skip_reason=skip_reason):
            await _record_plan_change(session, run)
        await session.commit()


async def _store_replacement(
    session_factory: async_sessionmaker[AsyncSession],
    reference_id: uuid.UUID,
    data: dict[str, Any],
) -> None:
    async with session_factory() as session:
        reference = await session.get(Reference, reference_id)
        if reference is None:
            return
        reference.replacement = {**data, "reason": "retracted"}
        reference.updated_at = datetime.now(UTC)
        await session.commit()


async def find_replacements(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str | uuid.UUID,
    *,
    crossref: CrossrefClient | None,
    openalex: OpenAlexClient | None,
) -> int:
    """Cari pengganti untuk referensi problem; kembalikan jumlah diproses."""
    identifier = _uuid(run_id)
    targets = await _problem_references(session_factory, identifier)
    if not targets:
        await _skip(session_factory, identifier, "no_problem_references")
        return 0
    if crossref is None or openalex is None:
        await _skip(session_factory, identifier, "clients_unavailable")
        return 0

    await _tool_call(
        session_factory,
        identifier,
        ACTION,
        "Mencari artikel pengganti terverifikasi.",
    )
    candidates = 0
    none_found = 0
    errors: list[str] = []
    processed = 0
    duration_ms = 0
    for reference_id in targets:
        result = await run_find_replacement(
            {"reference_id": str(reference_id), "reason": "retracted"},
            session_factory=session_factory,
            crossref=crossref,
            openalex=openalex,
        )
        duration_ms += int((result.get("meta") or {}).get("duration_ms") or 0)
        if not result.get("ok"):
            error = result.get("error") or {}
            errors.append(str(error.get("code") or "INTERNAL"))
            continue
        data = result.get("data") or {}
        await _store_replacement(session_factory, reference_id, data)
        processed += 1
        candidates += len(data.get("candidates") or [])
        none_found += int(bool(data.get("none_found")))

    await _finish_tool(
        session_factory,
        identifier,
        ACTION,
        {"ok": processed > 0, "meta": {"duration_ms": duration_ms}},
        progress={
            "references": len(targets),
            "processed": processed,
            "candidates": candidates,
            "none_found": none_found,
            "errors": len(errors),
        },
    )
    if processed == 0:
        await _mark_plan(
            session_factory,
            identifier,
            "skipped",
            skip_reason=SKIP_REASONS["metadata_errors"],
        )
    elif candidates == 0:
        await _mark_plan(
            session_factory,
            identifier,
            "skipped",
            skip_reason=SKIP_REASONS["no_verified_candidates"],
        )
    logger.info(
        "Pencarian pengganti selesai: %d referensi, %d kandidat, %d galat.",
        processed,
        candidates,
        len(errors),
    )
    return processed


__all__ = ["ACTION", "find_replacements"]
