"""Event run: penomoran, penyimpanan, siaran dalam proses, dan bingkai SSE.

Satu sumber kebenaran untuk daftar event dan aliran SSE. Penomoran ``seq``
dilakukan di bawah kunci baris run supaya tidak pernah bolong atau kembar.
Payload tidak boleh memuat teks proposal; pemanggil bertanggung jawab memilih
pesan pendek yang aman ditampilkan.
"""

from __future__ import annotations

import asyncio
import json
import re
import uuid
from collections import defaultdict
from collections.abc import AsyncIterator, Mapping
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import TERMINAL_RUN_STATUSES, Run, RunEvent, RunEventType, RunStatus

DEFAULT_PAYLOAD_MAX_BYTES = 4096
DEFAULT_MESSAGE_MAX = 300
LLM_DEGRADED_KIND = "llm_degraded"
LLM_DEGRADED_MESSAGE = (
    "Model AI tidak dapat dihubungi; pemeriksaan berlanjut tanpa penalaran model."
)
SAFE_ERROR_CODE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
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
    """Ambil run dengan kunci baris agar penomoran event berurutan.

    ``populate_existing`` memaksa nilai dibaca ulang dari basis data; tanpa itu
    sesi yang sudah memuat run lebih awal akan memakai status lama walau baris
    sudah berubah dan terkunci.
    """
    run = await session.scalar(
        sa.select(Run)
        .where(Run.id == run_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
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


async def emit_thought(
    session: AsyncSession,
    run: Run,
    *,
    source: str,
    summary: str,
    planner: str,
    payload_max_bytes: int = DEFAULT_PAYLOAD_MAX_BYTES,
    message_max: int = DEFAULT_MESSAGE_MAX,
) -> EventView:
    """Rekam satu event ``thought`` penalaran model di transaksi pemanggil.

    ``summary`` wajib merangkum keputusan, bukan isi proposal (aturan privasi).
    ``planner`` bernilai ``"model"`` atau ``"fallback_deterministic"`` supaya
    pengguna tahu jalur mana yang dipakai. Pemanggil yang melakukan commit.
    """
    return await record_event(
        session,
        run,
        RunEventType.THOUGHT,
        message=f"Penalaran: {summary}",
        payload={"source": source, "summary": summary, "planner": planner},
        payload_max_bytes=payload_max_bytes,
        message_max=message_max,
    )


def _safe_error_code(code: str) -> str:
    return code if SAFE_ERROR_CODE.fullmatch(code) else "MODEL_ERROR"


async def record_llm_degraded(
    session: AsyncSession,
    run: Run,
    *,
    code: str,
) -> bool:
    """Catat degradasi model AI sekali per run; kembalikan ``True`` bila baru."""
    rows = await session.scalars(
        sa.select(RunEvent).where(
            RunEvent.run_id == run.id,
            RunEvent.type == RunEventType.STATUS,
        )
    )
    for event in rows:
        payload = event.payload
        if isinstance(payload, Mapping) and payload.get("kind") == LLM_DEGRADED_KIND:
            return False
    await record_event(
        session,
        run,
        RunEventType.STATUS,
        message=LLM_DEGRADED_MESSAGE,
        payload={
            "kind": LLM_DEGRADED_KIND,
            "degraded": True,
            "code": _safe_error_code(code),
        },
    )
    return True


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


def terminal_status_frame(status: RunStatus, seq: int) -> EventView:
    """Bingkai status akhir dari baris run, dipakai bila event status tak ada.

    Sebagian jalur (misalnya proses agen yang mati lalu ditandai gagal oleh
    pengawas) mengubah status run tanpa menulis event. Tanpa bingkai ini klien
    tidak pernah tahu pemeriksaan berakhir. Bingkai tidak dipersistensi.
    """
    return {
        "seq": max(1, seq),
        "type": RunEventType.STATUS.value,
        "tool_name": None,
        "message": "Status akhir pemeriksaan diambil dari basis data.",
        "payload": {"status": status.value},
        "created_at": to_iso_z(datetime.now(UTC)),
    }


async def _read_batch(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
    after_seq: int,
    batch_limit: int,
) -> tuple[list[EventView], RunStatus | None]:
    """Baca satu batch event dan status run; status ``None`` berarti run hilang."""
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return [], None
        events = await load_events_after(
            session,
            run_id,
            after_seq,
            limit=batch_limit,
        )
        return events, run.status


async def _stream_batches(
    run_id: uuid.UUID,
    after_seq: int,
    session_factory: async_sessionmaker[AsyncSession],
    batch_limit: int,
) -> AsyncIterator[EventView]:
    """Alirkan riwayat per batch supaya memori tidak tumbuh tanpa batas."""
    cursor = after_seq
    while True:
        events, status = await _read_batch(
            session_factory,
            run_id,
            cursor,
            batch_limit,
        )
        if status is None or not events:
            return
        for event in events:
            cursor = event["seq"]
            yield event
            if _is_terminal_event(event):
                return
        if len(events) < batch_limit:
            return


async def stream_run_events(
    run_id: uuid.UUID,
    after_seq: int,
    session_factory: async_sessionmaker[AsyncSession],
    broker: RunEventBroker,
    *,
    heartbeat_seconds: float = 15.0,
    poll_seconds: float = 1.5,
    batch_limit: int = 200,
) -> AsyncIterator[str]:
    """Hasilkan bingkai SSE tanpa kehilangan event di antara backlog dan siaran.

    Langganan dibuka sebelum backlog dibaca. Event yang tiba saat backlog
    dibaca akan muncul di dua jalur dan dibuang lewat pemeriksaan ``seq``.
    Riwayat dibaca per batch, dan saat antrean sepi basis data diperiksa ulang
    supaya event dari proses lain (seed atau replay) tetap sampai. Bila run
    berakhir tanpa event status, klien menerima satu bingkai status sintetis
    dari baris run lalu aliran ditutup.
    """
    queue = broker.subscribe(run_id)
    loop = asyncio.get_running_loop()
    try:
        last_seq = after_seq
        async for event in _stream_batches(run_id, after_seq, session_factory, batch_limit):
            last_seq = event["seq"]
            yield format_sse_event(event)
            if _is_terminal_event(event):
                return

        status = await _run_status(session_factory, run_id)
        if status is None:
            return
        if status in TERMINAL_RUN_STATUSES:
            yield format_sse_event(terminal_status_frame(status, last_seq + 1))
            return

        last_ping = loop.time()
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=poll_seconds)
            except TimeoutError:
                events, status = await _read_batch(
                    session_factory,
                    run_id,
                    last_seq,
                    batch_limit,
                )
                for item in events:
                    last_seq = item["seq"]
                    yield format_sse_event(item)
                    if _is_terminal_event(item):
                        return
                if status is None:
                    return
                if status in TERMINAL_RUN_STATUSES:
                    yield format_sse_event(terminal_status_frame(status, last_seq + 1))
                    return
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


async def _run_status(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: uuid.UUID,
) -> RunStatus | None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        return run.status if run is not None else None
