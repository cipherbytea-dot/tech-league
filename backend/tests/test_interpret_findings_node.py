"""Uji node ``interpret_findings`` dengan provider tiruan.

Deterministik, tanpa jaringan. Provider sukses/gagal dipalsukan; kasus JSON
rusak memakai ``ReasoningProvider`` di atas transport httpx tiruan.
"""

from __future__ import annotations

import socket
import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
import sqlalchemy as sa
from conftest import mock_client

from app.agent.nodes.interpret import interpret_findings
from app.db.models import (
    Confidence,
    Finding,
    FindingStatus,
    Run,
    RunEvent,
    Severity,
)
from app.services.reasoning import (
    INVALID_RESPONSE,
    PROVIDER_NOT_CONFIGURED,
    JsonCompletionResult,
    ReasoningProvider,
)


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Node interpretasi tidak boleh membuka koneksi jaringan di dalam uji."""

    def blocked_connect(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji node interpretasi tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked_connect)
    monkeypatch.setattr(socket, "create_connection", blocked_connect)


class FakeProvider:
    """Provider tiruan dengan hasil JSON tetap."""

    available = True

    def __init__(self, result: JsonCompletionResult) -> None:
        self.result = result
        self.calls = 0

    async def complete_json_result(
        self,
        prompt: str,
        *,
        system: str | None = None,
    ) -> JsonCompletionResult:
        self.calls += 1
        assert prompt
        assert system
        return self.result


async def _prepare_run(app: Any, *, severity: Severity) -> uuid.UUID:
    dataset = app.state.dataset
    now = datetime.now(UTC)
    async with app.state.session_factory() as session:
        run = await session.get(Run, dataset.run.id)
        assert run is not None
        await session.execute(sa.delete(RunEvent).where(RunEvent.run_id == run.id))
        await session.execute(sa.delete(Finding).where(Finding.run_id == run.id))
        await session.flush()
        session.add(
            Finding(
                id=uuid.uuid4(),
                run_id=run.id,
                code="CATATAN_MODEL",
                title="Temuan catatan sintetis",
                description="Deskripsi temuan catatan sintetis.",
                severity=severity,
                confidence=Confidence.PERKIRAAN,
                evidence={
                    "guide_page": 2,
                    "draft_page": 3,
                    "excerpt": "potongan sintetis",
                },
                status=FindingStatus.OPEN,
                proposal=None,
                created_at=now,
                updated_at=now,
            )
        )
        await session.commit()
        return run.id


async def _events(app: Any, run_id: uuid.UUID) -> list[RunEvent]:
    async with app.state.session_factory() as session:
        return list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )


@pytest.mark.asyncio
async def test_interpret_findings_menyimpan_ai_note_untuk_catatan(app: Any) -> None:
    run_id = await _prepare_run(app, severity=Severity.CATATAN)
    provider = FakeProvider(
        JsonCompletionResult({"note": "Temuan ini penting agar format tetap konsisten."})
    )

    interpreted = await interpret_findings(
        app.state.session_factory,
        run_id,
        reasoning_provider=provider,
    )

    async with app.state.session_factory() as session:
        finding = await session.scalar(
            sa.select(Finding).where(Finding.run_id == run_id)
        )
    events = await _events(app, run_id)
    assert interpreted == 1
    assert provider.calls == 1
    assert finding is not None
    assert finding.ai_note == "Temuan ini penting agar format tetap konsisten."
    assert finding.status == FindingStatus.OPEN
    assert finding.evidence["excerpt"] == "potongan sintetis"
    tool_call = next(
        event
        for event in events
        if event.type.value == "tool_call" and event.tool_name == "interpret_findings"
    )
    tool_result = next(
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "interpret_findings"
    )
    thought = next(event for event in events if event.type.value == "thought")
    assert thought.seq < tool_call.seq < tool_result.seq
    assert tool_result.payload["has_note"] is True
    assert tool_result.payload["interpreted"] == 1
    assert not [
        event
        for event in events
        if event.type.value == "status" and (event.payload or {}).get("kind") == "llm_degraded"
    ]


@pytest.mark.asyncio
async def test_interpret_findings_mengabaikan_temuan_penggugur(app: Any) -> None:
    run_id = await _prepare_run(app, severity=Severity.PENGGUGUR)
    provider = FakeProvider(JsonCompletionResult({"note": "Tidak boleh dipakai."}))

    interpreted = await interpret_findings(
        app.state.session_factory,
        run_id,
        reasoning_provider=provider,
    )

    async with app.state.session_factory() as session:
        finding = await session.scalar(sa.select(Finding).where(Finding.run_id == run_id))
    events = await _events(app, run_id)
    assert interpreted == 0
    assert provider.calls == 0
    assert finding is not None and finding.ai_note is None
    assert events == []


@pytest.mark.asyncio
async def test_interpret_findings_provider_gagal_mencatat_degradasi(app: Any) -> None:
    run_id = await _prepare_run(app, severity=Severity.CATATAN)
    provider = FakeProvider(JsonCompletionResult(None, "UPSTREAM_TIMEOUT"))

    interpreted = await interpret_findings(
        app.state.session_factory,
        run_id,
        reasoning_provider=provider,
    )

    async with app.state.session_factory() as session:
        finding = await session.scalar(sa.select(Finding).where(Finding.run_id == run_id))
    events = await _events(app, run_id)
    degraded = [
        event
        for event in events
        if event.type.value == "status" and (event.payload or {}).get("kind") == "llm_degraded"
    ]
    tool_result = next(
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "interpret_findings"
    )
    assert interpreted == 0
    assert finding is not None and finding.ai_note is None
    assert len(degraded) == 1
    assert degraded[0].payload["code"] == "UPSTREAM_TIMEOUT"
    assert tool_result.payload["has_note"] is False
    assert tool_result.payload["code"] == "UPSTREAM_TIMEOUT"


@pytest.mark.asyncio
async def test_interpret_findings_json_rusak_mencatat_invalid_response(app: Any) -> None:
    run_id = await _prepare_run(app, severity=Severity.CATATAN)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "bukan json"}}]},
        )

    async with mock_client(handler) as client:
        provider = ReasoningProvider(
            base_url="https://contoh.test/v1",
            api_key="kunci-uji",
            model="model-uji",
            timeout=60.0,
            client=client,
            sleep=_no_sleep,
        )
        interpreted = await interpret_findings(
            app.state.session_factory,
            run_id,
            reasoning_provider=provider,
        )

    async with app.state.session_factory() as session:
        finding = await session.scalar(sa.select(Finding).where(Finding.run_id == run_id))
    events = await _events(app, run_id)
    degraded = [
        event
        for event in events
        if event.type.value == "status" and (event.payload or {}).get("kind") == "llm_degraded"
    ]
    assert interpreted == 0
    assert finding is not None and finding.ai_note is None
    assert len(degraded) == 1
    assert degraded[0].payload["code"] == INVALID_RESPONSE


@pytest.mark.asyncio
async def test_interpret_findings_tanpa_provider_mencatat_degradasi(app: Any) -> None:
    run_id = await _prepare_run(app, severity=Severity.CATATAN)

    interpreted = await interpret_findings(
        app.state.session_factory,
        run_id,
        reasoning_provider=None,
    )

    async with app.state.session_factory() as session:
        finding = await session.scalar(sa.select(Finding).where(Finding.run_id == run_id))
    events = await _events(app, run_id)
    degraded = [
        event
        for event in events
        if event.type.value == "status" and (event.payload or {}).get("kind") == "llm_degraded"
    ]
    tool_result = next(
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "interpret_findings"
    )
    assert interpreted == 0
    assert finding is not None and finding.ai_note is None
    assert len(degraded) == 1
    assert degraded[0].payload["code"] == PROVIDER_NOT_CONFIGURED
    assert tool_result.payload["status"] == "skipped"


async def _no_sleep(seconds: float) -> None:
    return None
