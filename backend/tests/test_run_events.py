"""Uji penomoran event, batas payload, dan aliran tanpa kehilangan event."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest
import sqlalchemy as sa

from app.db.models import Run, RunEvent
from app.services.run_events import (
    EventRejected,
    RunEventBroker,
    append_event,
    format_ping,
    format_sse_event,
    record_llm_degraded,
    stream_run_events,
)


@pytest.mark.asyncio
async def test_append_event_menambah_seq_dan_menyiarkan(app: Any) -> None:
    run = app.state.dataset.run
    broker: RunEventBroker = app.state.broker
    queue = broker.subscribe(run.id)

    async with app.state.session_factory() as session:
        view = await append_event(
            session,
            broker,
            run.id,
            "tool_result",
            tool_name="query_crossref",
            message="Rujukan cocok.",
            payload={
                "status": "ok",
                "duration_ms": 210,
                "progress": {"checked_refs": 2, "total_refs": 15},
                "eta_seconds": 9,
            },
        )

    assert view["seq"] == 4
    assert queue.get_nowait()["seq"] == 4
    broker.unsubscribe(run.id, queue)


@pytest.mark.asyncio
async def test_stream_tanpa_duplikat_setelah_sambung_ulang(app: Any) -> None:
    run = app.state.dataset.run
    broker: RunEventBroker = app.state.broker
    async with app.state.session_factory() as session:
        await append_event(
            session,
            broker,
            run.id,
            "tool_result",
            tool_name="query_crossref",
            payload={"status": "ok", "duration_ms": 200},
        )
        await append_event(
            session,
            broker,
            run.id,
            "status",
            payload={"status": "completed"},
        )

    generator = stream_run_events(
        run.id,
        3,
        app.state.session_factory,
        broker,
        heartbeat_seconds=0.01,
        poll_seconds=0.01,
    )
    seqs = []
    async for frame in generator:
        if "event: run_event" not in frame:
            continue
        seqs.append(json.loads(frame.split("data: ", 1)[1])["seq"])

    assert seqs == [4, 5]


@pytest.mark.asyncio
async def test_stream_menemukan_event_dari_proses_lain(app: Any) -> None:
    run = app.state.dataset.run
    local_broker = RunEventBroker()
    generator = stream_run_events(
        run.id,
        3,
        app.state.session_factory,
        local_broker,
        heartbeat_seconds=0.01,
        poll_seconds=0.01,
    )
    pending = asyncio.create_task(anext(generator))
    await asyncio.sleep(0)

    async with app.state.session_factory() as session:
        await append_event(
            session,
            RunEventBroker(),
            run.id,
            "tool_result",
            tool_name="query_doaj",
            message="Ditemukan di sumber ketiga.",
            payload={"status": "ok", "duration_ms": 300},
        )

    frame = await asyncio.wait_for(pending, timeout=1)
    deadline = asyncio.get_running_loop().time() + 2.0
    while '"seq":4' not in frame and asyncio.get_running_loop().time() < deadline:
        frame = await asyncio.wait_for(anext(generator), timeout=1)
    assert '"seq":4' in frame
    assert '"query_doaj"' in frame
    await generator.aclose()


@pytest.mark.asyncio
async def test_payload_lebih_dari_empat_kb_ditolak(app: Any) -> None:
    run = app.state.dataset.run
    async with app.state.session_factory() as session:
        with pytest.raises(EventRejected) as error:
            await append_event(
                session,
                app.state.broker,
                run.id,
                "tool_result",
                payload={"isi": "x" * 5000},
            )

    assert error.value.code == "PAYLOAD_TOO_LARGE"


@pytest.mark.asyncio
async def test_pesan_lebih_dari_tiga_ratus_karakter_ditolak(app: Any) -> None:
    run = app.state.dataset.run
    async with app.state.session_factory() as session:
        with pytest.raises(EventRejected) as error:
            await append_event(
                session,
                app.state.broker,
                run.id,
                "tool_call",
                message="x" * 301,
            )

    assert error.value.code == "MESSAGE_TOO_LONG"


def test_bingkai_sse_dan_ping_berbentuk_tetap() -> None:
    frame = format_sse_event(
        {
            "seq": 7,
            "type": "tool_call",
            "tool_name": "read_document",
            "message": "Membaca.",
            "payload": {},
            "created_at": "2026-12-13T08:30:00Z",
        }
    )

    assert frame.startswith("id: 7\nevent: run_event\ndata: {")
    assert frame.endswith("\n\n")
    assert format_ping() == "event: ping\ndata: {}\n\n"


@pytest.mark.asyncio
async def test_record_llm_degraded_idempoten_dan_tidak_mengubah_status(
    app: Any,
) -> None:
    run_id = app.state.dataset.run.id
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        before_status = run.status
        first = await record_llm_degraded(
            session,
            run,
            code="UPSTREAM_TIMEOUT",
        )
        await session.commit()

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        second = await record_llm_degraded(
            session,
            run,
            code="UPSTREAM_UNAVAILABLE",
        )
        await session.commit()
        rows = list(
            await session.scalars(
                sa.select(RunEvent).where(
                    RunEvent.run_id == run_id,
                    RunEvent.type == "status",
                )
            )
        )
        degraded = [row for row in rows if (row.payload or {}).get("kind") == "llm_degraded"]
        assert run.status == before_status

    assert first is True
    assert second is False
    assert len(degraded) == 1
    assert degraded[0].payload == {
        "kind": "llm_degraded",
        "degraded": True,
        "code": "UPSTREAM_TIMEOUT",
    }
    assert degraded[0].message == (
        "Model AI tidak dapat dihubungi; pemeriksaan berlanjut tanpa penalaran model."
    )
