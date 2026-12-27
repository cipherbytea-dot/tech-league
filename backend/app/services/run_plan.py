"""Penutupan rencana kerja setelah run mencapai status terminal ``completed``.

Helper dipakai jalur graf murni dan worker antrean. Keduanya boleh memanggil
berulang; hanya perubahan nyata yang menghasilkan event ``plan``.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import RunStatus
from app.services.final_approval import PLAN_ACTION
from app.services.run_events import EventView, RunEventBroker, lock_run, record_event

CLOSED_STEP_STATUSES = frozenset({"pending", "running"})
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
    ("triage_and_score", "Menghitung skor kesiapan"),
    ("find_replacement", "Mencari pengganti terverifikasi"),
    ("build_proposals", "Menyusun usulan perbaikan"),
    (PLAN_ACTION, "Persetujuan final atas hasil pemeriksaan"),
    ("write_revision", "Menulis berkas revisi"),
    ("send_package", "Mengirim paket final"),
)


def initial_plan() -> list[dict[str, Any]]:
    """Rencana kerja awal kanonik dengan seluruh langkah berstatus ``pending``."""
    return [
        {
            "step": index,
            "action": action,
            "label": label,
            "status": "pending",
            "reason": "",
        }
        for index, (action, label) in enumerate(CANONICAL_PLAN_STEPS, start=1)
    ]


async def set_plan_step(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker | None,
    run_id: uuid.UUID,
    action: str,
    status: str,
) -> EventView | None:
    """Ubah status satu langkah kanonik dan siarkan rencana terbaru."""
    async with session_factory() as session:
        run = await lock_run(session, run_id)
        plan = run.plan or []
        updated: list[dict[str, Any]] = [
            {**step, "status": status} if step.get("action") == action else step for step in plan
        ]
        if updated == plan:
            return None
        run.plan = updated
        view = await record_event(
            session,
            run,
            "plan",
            message="Rencana kerja diperbarui.",
            payload={"plan": updated},
        )
        await session.commit()
    if broker is not None:
        broker.publish(run_id, view)
    return view


async def close_completed_plan(
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker | None,
    run_id: uuid.UUID,
) -> EventView | None:
    """Tutup langkah belum selesai pada run ``completed`` dan siarkan rencana final."""
    async with session_factory() as session:
        run = await lock_run(session, run_id)
        if run.status != RunStatus.COMPLETED:
            return None
        plan = run.plan or []
        updated: list[dict[str, Any]] = [
            {**step, "status": "done"} if step.get("status") in CLOSED_STEP_STATUSES else step
            for step in plan
        ]
        if updated == plan:
            return None
        run.plan = updated
        view = await record_event(session, run, "plan", payload={"plan": updated})
        await session.commit()
    if broker is not None:
        broker.publish(run_id, view)
    return view


__all__ = [
    "CANONICAL_PLAN_STEPS",
    "close_completed_plan",
    "initial_plan",
    "set_plan_step",
]
