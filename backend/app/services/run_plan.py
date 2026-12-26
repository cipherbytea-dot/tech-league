"""Penutupan rencana kerja setelah run mencapai status terminal ``completed``.

Helper dipakai jalur graf murni dan worker antrean. Keduanya boleh memanggil
berulang; hanya perubahan nyata yang menghasilkan event ``plan``.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import RunStatus
from app.services.run_events import EventView, RunEventBroker, lock_run, record_event

CLOSED_STEP_STATUSES = frozenset({"pending", "running"})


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


__all__ = ["close_completed_plan"]
