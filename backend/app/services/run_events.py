"""Event run: penomoran, penyimpanan, siaran dalam proses, dan bingkai SSE.

Satu sumber kebenaran untuk daftar event dan aliran SSE. Penomoran ``seq``
dilakukan di bawah kunci baris run supaya tidak pernah bolong atau kembar.
Payload tidak boleh memuat teks proposal; pemanggil bertanggung jawab memilih
pesan pendek yang aman ditampilkan.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections import defaultdict
from collections.abc import AsyncIterator, Mapping
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import TERMINAL_RUN_STATUSES, Run, RunEvent, RunEventType

DEFAULT_PAYLOAD_MAX_BYTES = 4096
DEFAULT_MESSAGE_MAX = 300
EventView = dict[str, Any]


class RunNotFound(Exception):
    """Run yang dituju tidak ada saat event hendak ditulis."""


class EventRejected(Exception):
    """Event melanggar batas bentuk atau ukuran kontrak."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class RunEventBroker:
    """Siaran event dalam proses, satu antrean per koneksi SSE."""

    def __init__(self) -> None:
        self._queues: dict[uuid.UUID, set[asyncio.Queue[EventView]]] = defaultdict(set)

    def subscribe(self, run_id: uuid.UUID) -> asyncio.Queue[EventView]:
        queue: asyncio.Queue[EventView] = asyncio.Queue()
        self._queues[run_id].add(queue)
        return queue

    def unsubscribe(self, run_id: uuid.UUID, queue: asyncio.Queue[EventView]) -> None:
        listeners = self._queues.get(run_id)
        if listeners is None:
            return
        listeners.discard(queue)
        if not listeners:
            self._queues.pop(run_id, None)

    def publish(self, run_id: uuid.UUID, event: EventView) -> None:
        for queue in list(self._queues.get(run_id, ())):
            queue.put_nowait(event)

    def subscriber_count(self, run_id: uuid.UUID) -> int:
        return len(self._queues.get(run_id, ()))


def to_iso_z(value: datetime) -> str:
    """Format waktu UTC sebagai ISO-8601 berakhiran ``Z``."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def event_view(event: RunEvent) -> EventView:
    """Ubah baris event menjadi bentuk JSON kontrak."""
    return {
        "seq": event.seq,
        "type": event.type.value,
        "tool_name": event.tool_name,
        "message": event.message,
        "payload": event.payload,
        "created_at": to_iso_z(event.created_at),
    }


def _payload_bytes(payload: Mapping[str, Any]) -> int:
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return len(encoded.encode("utf-8"))


def validate_event(
    payload: Mapping[str, Any],
    message: str | None,
    *,
    payload_max_bytes: int = DEFAULT_PAYLOAD_MAX_BYTES,
    message_max: int = DEFAULT_MESSAGE_MAX,
) -> None:
    """Tolak event yang melampaui batas kontrak sebelum menyentuh basis data."""
    if len(payload) and _payload_bytes(payload) > payload_max_bytes:
        raise EventRejected(
            "PAYLOAD_TOO_LARGE",
            f"Payload event melebihi {payload_max_bytes} bita.",
        )
    if message is not None and len(message) > message_max:
        raise EventRejected(
            "MESSAGE_TOO_LONG",
            f"Pesan event melebihi {message_max} karakter.",
        )


async def lock_run(session: AsyncSession, run_id: uuid.UUID) -> Run:
    """Ambil run dengan kunci baris agar penomoran event berurutan."""
    run = await session.scalar(sa.select(Run).where(Run.id == run_id).with_for_update())
    if run is None:
        raise RunNotFound(str(run_id))
    return run


async def record_event(
    session: AsyncSession,
    run: Run,
    event_type: RunEventType | str,
    *,
    tool_name: str | None = None,
    message: str | None = None,
    payload: Mapping[str, Any] | None = None,
    now: datetime | None = None,
    payload_max_bytes: int = DEFAULT_PAYLOAD_MAX_BYTES,
    message_max: int = DEFAULT_MESSAGE_MAX,
) -> EventView:
    """Tambahkan event ke transaksi pemanggil, tanpa commit dan tanpa siaran."""
    body = dict(payload or {})
    validate_event(
        body,
        message,
        payload_max_bytes=payload_max_bytes,
        message_max=message_max,
    )

    next_seq = await session.scalar(
        sa.select(sa.func.coalesce(sa.func.max(RunEvent.seq), 0) + 1).where(
            RunEvent.run_id == run.id
        )
    )
    created_at = now or datetime.now(UTC)
    event = RunEvent(
        run_id=run.id,
        seq=int(next_seq or 1),
        type=RunEventType(event_type),
        tool_name=tool_name,
        message=message,
        payload=body,
        created_at=created_at,
    )
    session.add(event)
    await session.flush()
    return event_view(event)


async def append_event(
    session: AsyncSession,
    broker: RunEventBroker,
    run_id: uuid.UUID,
    event_type: RunEventType | str,
    *,
    tool_name: str | None = None,
    message: str | None = None,
    payload: Mapping[str, Any] | None = None,
    now: datetime | None = None,
    payload_max_bytes: int = DEFAULT_PAYLOAD_MAX_BYTES,
    message_max: int = DEFAULT_MESSAGE_MAX,
) -> EventView:
    """Tulis satu event dalam transaksi sendiri, lalu siarkan setelah commit."""
    run = await lock_run(session, run_id)
    view = await record_event(
        session,
        run,
        event_type,
        tool_name=tool_name,
        message=message,
        payload=payload,
        now=now,
        payload_max_bytes=payload_max_bytes,
        message_max=message_max,
    )
    await session.commit()
    broker.publish(run_id, view)
    return view


async def load_events_after(
    session: AsyncSession,
    run_id: uuid.UUID,
    after_seq: int,
    *,
    limit: int | None = None,
) -> list[EventView]:
    """Baca event dengan ``seq`` lebih besar dari ``after_seq``, urut naik."""
    statement = (
        sa.select(RunEvent)
        .where(RunEvent.run_id == run_id, RunEvent.seq > after_seq)
        .order_by(RunEvent.seq)
    )
    if limit is not None:
        statement = statement.limit(limit)
    rows = (await session.scalars(statement)).all()
    return [event_view(row) for row in rows]


def format_sse_event(event: EventView) -> str:
    """Bingkai SSE dengan ``id`` dan ``event: run_event``."""
    data = json.dumps(event, ensure_ascii=False, separators=(",", ":"))
    return f"id: {event['seq']}\nevent: run_event\ndata: {data}\n\n"


def format_ping() -> str:
    """Heartbeat agar proxy tidak memutus koneksi yang sepi."""
    return "event: ping\ndata: {}\n\n"


def _is_terminal_event(event: EventView) -> bool:
    if event["type"] != RunEventType.STATUS.value:
        return False
    status = event["payload"].get("status")
    return status in {item.value for item in TERMINAL_RUN_STATUSES}


async def _snapshot(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    after_seq: int,
) -> tuple[list[EventView], bool]:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            raise RunNotFound(str(run_id))
        events = await load_events_after(session, run_id, after_seq)
        terminal = run.status in TERMINAL_RUN_STATUSES
    return events, terminal


async def stream_run_events(
    run_id: uuid.UUID,
    after_seq: int,
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    *,
    heartbeat_seconds: float = 15.0,
    poll_seconds: float = 1.5,
) -> AsyncIterator[str]:
    """Hasilkan bingkai SSE tanpa kehilangan event di antara backlog dan siaran.

    Langganan dibuka sebelum backlog dibaca. Event yang tiba saat backlog
    dibaca akan muncul di dua jalur dan dibuang lewat pemeriksaan ``seq``.
    Saat antrean sepi, basis data diperiksa ulang supaya event dari proses lain
    (misalnya seed atau replay) tetap sampai walau broker berbeda proses.
    """
    queue = broker.subscribe(run_id)
    loop = asyncio.get_running_loop()
    try:
        backlog, terminal = await _snapshot(session_factory, run_id, after_seq)
        last_seq = after_seq
        for event in backlog:
            last_seq = max(last_seq, event["seq"])
            yield format_sse_event(event)
            if _is_terminal_event(event):
                return
        if terminal:
            return

        last_ping = loop.time()
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=poll_seconds)
            except TimeoutError:
                fresh = await _fetch_after(session_factory, run_id, last_seq)
                if fresh:
                    for event in fresh:
                        last_seq = event["seq"]
                        yield format_sse_event(event)
                        if _is_terminal_event(event):
                            return
                    continue
                if loop.time() - last_ping >= heartbeat_seconds:
                    last_ping = loop.time()
                    yield format_ping()
                continue

            if event["seq"] <= last_seq:
                continue
            last_seq = event["seq"]
            yield format_sse_event(event)
            if _is_terminal_event(event):
                return
    finally:
        broker.unsubscribe(run_id, queue)


async def _fetch_after(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    after_seq: int,
) -> list[EventView]:
    async with session_factory() as session:
        return await load_events_after(session, run_id, after_seq)
