"""Node ``interpret_findings``: penjelasan model untuk temuan ``catatan``.

Hanya temuan ``catatan`` berstatus ``open`` yang diproses. Model menulis satu
kalimat bahasa Indonesia mengapa temuan itu penting, lalu disimpan ke
``findings.ai_note``. Status, bukti, dan tingkat keparahan tidak pernah diubah.
Kegagalan model dicatat sebagai degradasi non-fatal dan ``ai_note`` dibiarkan
kosong.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Finding, FindingStatus, Run, Severity
from app.services.reasoning import (
    INVALID_RESPONSE,
    PROVIDER_NOT_CONFIGURED,
    ReasoningProvider,
)
from app.services.run_events import emit_thought, record_event, record_llm_degraded

TOOL_NAME = "interpret_findings"
MAX_NOTE_LENGTH = 300
INTERPRET_SYSTEM_PROMPT = (
    "Anda menjelaskan pentingnya satu temuan pemeriksaan proposal dalam satu "
    "kalimat bahasa Indonesia. Jangan mengarang fakta, jangan menyalahi bukti, "
    "dan jangan memberi vonis seperti plagiat, palsu, atau dijamin lolos. "
    'Balas hanya satu objek JSON {"note": "..."} tanpa teks lain. '
    f"Kalimat maksimum {MAX_NOTE_LENGTH} karakter."
)


def _uuid(value: str | uuid.UUID) -> uuid.UUID:
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


def _finding_prompt(finding: Finding) -> str:
    evidence = json.dumps(finding.evidence or {}, ensure_ascii=False, default=str)
    return (
        f"Kode temuan: {finding.code}\n"
        f"Judul: {finding.title}\n"
        f"Deskripsi: {finding.description}\n"
        f"Tingkat keyakinan: {finding.confidence.value}\n"
        f"Bukti: {evidence}\n"
        "Tulis satu kalimat penjelasan mengapa temuan ini penting bagi penulis."
    )


def _clean_note(value: Any) -> str | None:
    if not isinstance(value, dict):
        return None
    note = value.get("note")
    if not isinstance(note, str):
        return None
    cleaned = " ".join(note.split())[:MAX_NOTE_LENGTH]
    return cleaned or None


async def _targets(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
) -> list[Finding]:
    async with session_factory() as session:
        return list(
            await session.scalars(
                sa.select(Finding)
                .where(
                    Finding.run_id == run_id,
                    Finding.severity == Severity.CATATAN,
                    Finding.status == FindingStatus.OPEN,
                )
                .order_by(Finding.created_at, Finding.id)
            )
        )


async def _record_start(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    *,
    count: int,
    provider_present: bool,
) -> None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        await emit_thought(
            session,
            run,
            source=TOOL_NAME,
            summary=(
                f"Menulis penjelasan untuk {count} temuan catatan."
                if provider_present
                else "LLM tidak dikonfigurasi; penjelasan temuan catatan dilewati."
            ),
            planner="model" if provider_present else "fallback_deterministic",
        )
        await record_event(
            session,
            run,
            "tool_call",
            tool_name=TOOL_NAME,
            message="Menulis penjelasan temuan catatan.",
            payload={"status": "running"},
        )
        await session.commit()


async def _record_unavailable(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    *,
    total: int,
) -> None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return
        await record_llm_degraded(session, run, code=PROVIDER_NOT_CONFIGURED)
        await record_event(
            session,
            run,
            "tool_result",
            tool_name=TOOL_NAME,
            message="Penjelasan model tidak tersedia.",
            payload={
                "status": "skipped",
                "has_note": False,
                "interpreted": 0,
                "total": total,
            },
        )
        await session.commit()


async def _collect_notes(
    targets: list[Finding],
    reasoning_provider: ReasoningProvider,
) -> tuple[dict[uuid.UUID, str], str | None]:
    notes: dict[uuid.UUID, str] = {}
    first_error: str | None = None
    for finding in targets:
        result = await reasoning_provider.complete_json_result(
            _finding_prompt(finding),
            system=INTERPRET_SYSTEM_PROMPT,
        )
        if not result.ok:
            first_error = first_error or result.error_code or INVALID_RESPONSE
            continue
        note = _clean_note(result.value)
        if note is None:
            first_error = first_error or INVALID_RESPONSE
            continue
        notes[finding.id] = note
    return notes, first_error


async def _save_notes(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    notes: dict[uuid.UUID, str],
    *,
    first_error: str | None,
    total: int,
) -> None:
    now = datetime.now(UTC)
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise LookupError("Run tidak ditemukan.")
        for finding_id, note in notes.items():
            finding = await session.get(Finding, finding_id)
            if (
                finding is None
                or finding.run_id != run_id
                or finding.severity != Severity.CATATAN
                or finding.status != FindingStatus.OPEN
            ):
                continue
            finding.ai_note = note
            finding.updated_at = now
        if first_error is not None:
            await record_llm_degraded(session, run, code=first_error)
        await record_event(
            session,
            run,
            "tool_result",
            tool_name=TOOL_NAME,
            message=(
                "Penjelasan temuan catatan disusun."
                if notes and first_error is None
                else "Penjelasan temuan catatan gagal disusun."
                if first_error is not None and not notes
                else "Sebagian penjelasan temuan catatan disusun."
            ),
            payload={
                "status": "done" if notes and first_error is None else "error",
                "has_note": bool(notes),
                "interpreted": len(notes),
                "total": total,
                **({"code": first_error} if first_error else {}),
            },
        )
        await session.commit()


async def interpret_findings(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str | uuid.UUID,
    *,
    reasoning_provider: ReasoningProvider | None = None,
) -> int:
    """Tulis ``ai_note`` untuk temuan ``catatan``; kembalikan jumlah terisi."""
    identifier = _uuid(run_id)
    targets = await _targets(session_factory, identifier)
    if not targets:
        return 0
    provider_present = reasoning_provider is not None and bool(
        getattr(reasoning_provider, "available", True)
    )
    await _record_start(
        session_factory,
        identifier,
        count=len(targets),
        provider_present=provider_present,
    )
    if not provider_present:
        await _record_unavailable(session_factory, identifier, total=len(targets))
        return 0
    assert reasoning_provider is not None
    notes, first_error = await _collect_notes(targets, reasoning_provider)
    await _save_notes(
        session_factory,
        identifier,
        notes,
        first_error=first_error,
        total=len(targets),
    )
    return len(notes)


__all__ = ["INTERPRET_SYSTEM_PROMPT", "TOOL_NAME", "interpret_findings"]
