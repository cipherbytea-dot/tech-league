"""Uji node AI graf agen: plan_work dan build_proposals.

Seluruh uji tanpa jaringan; transport httpx dipalsukan dan respons model dibaca
dari ``fixtures/llm/``. Invarian gerbang Persetujuan Final tidak berubah.
"""

from __future__ import annotations

import socket
import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
import sqlalchemy as sa
from conftest import mock_client, tape_response

from app.agent.graph import build_agent_graph, graph_config
from app.db.models import Finding, FindingStatus, Run, RunEvent, RunStatus, Severity
from app.services.reasoning import ReasoningProvider

MARGIN_PROPOSAL = {"action": "set_margin", "params": {"side": "left", "cm": 3.0}}
FONT_PROPOSAL = {"action": "set_font_size", "params": {"pt": 12.0}}


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Node AI tidak boleh membuka koneksi jaringan di dalam uji."""

    def blocked_connect(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji node AI tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked_connect)
    monkeypatch.setattr(socket, "create_connection", blocked_connect)


async def _no_sleep(seconds: float) -> None:
    return None


def _reasoning(client: httpx.AsyncClient) -> ReasoningProvider:
    return ReasoningProvider(
        base_url="https://contoh.test/v1",
        api_key="kunci-uji",
        model="model-uji",
        timeout=60.0,
        client=client,
        sleep=_no_sleep,
    )


async def _prepare_run(
    app: Any,
    *,
    plan: list[dict[str, Any]] | None,
    findings: list[tuple[str, dict[str, Any] | None]],
) -> dict[str, Any]:
    """Buat run ``awaiting_approval`` dengan temuan uji dan plan opsional."""
    dataset = app.state.dataset
    now = datetime.now(UTC)
    async with app.state.session_factory() as session:
        run = await session.get(Run, dataset.run.id)
        assert run is not None
        run.status = RunStatus.AWAITING_APPROVAL
        run.plan = plan
        await session.execute(sa.delete(RunEvent).where(RunEvent.run_id == run.id))
        await session.execute(sa.delete(Finding).where(Finding.run_id == run.id))
        await session.flush()
        finding_ids: list[uuid.UUID] = []
        for code, proposal in findings:
            finding = Finding(
                id=uuid.uuid4(),
                run_id=run.id,
                code=code,
                title=f"Temuan {code}",
                description="Deskripsi temuan sintetis.",
                severity=Severity.PENGGUGUR,
                confidence="pasti",
                evidence={"guide_page": 2, "draft_page": 3, "excerpt": "2,54 cm"},
                status=FindingStatus.OPEN,
                proposal=proposal,
                created_at=now,
                updated_at=now,
            )
            session.add(finding)
            finding_ids.append(finding.id)
        await session.commit()
        return {"run_id": run.id, "finding_ids": finding_ids}


async def _invoke(
    app: Any,
    run_id: uuid.UUID,
    *,
    reasoning: ReasoningProvider | None = None,
) -> dict[str, Any]:
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        reasoning_provider=reasoning,
    )
    return await graph.ainvoke({"run_id": str(run_id)}, graph_config(run_id))


@pytest.mark.asyncio
async def test_plan_work_mengisi_plan_kosong_dengan_rencana_kanonik(app: Any) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )

    result = await _invoke(app, ids["run_id"])

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(
                    RunEvent.run_id == ids["run_id"],
                    RunEvent.type == "plan",
                )
            )
        )
    assert run is not None
    assert run.plan is not None
    assert run.plan[0]["action"] == "read_document"
    assert run.plan[-1]["action"] == "final_approval"
    assert run.plan[-1]["status"] == "running"
    assert all({"step", "action", "label", "status"} <= set(step) for step in run.plan)
    assert [step["step"] for step in run.plan] == list(range(1, len(run.plan) + 1))
    assert len(events) == 1
    assert events[0].payload["plan"] == run.plan


@pytest.mark.asyncio
async def test_plan_work_tidak_menimpa_plan_yang_sudah_ada(app: Any) -> None:
    existing = [
        {"step": 1, "action": "check_compliance", "label": "Periksa", "status": "done"},
        {
            "step": 2,
            "action": "final_approval",
            "label": "Persetujuan Final",
            "status": "running",
        },
    ]
    ids = await _prepare_run(
        app,
        plan=existing,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )

    await _invoke(app, ids["run_id"])

    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        plan_events = await session.scalar(
            sa.select(sa.func.count())
            .select_from(RunEvent)
            .where(RunEvent.run_id == ids["run_id"], RunEvent.type == "plan")
        )
    assert run is not None
    assert run.plan == existing
    assert plan_events == 0


@pytest.mark.asyncio
async def test_plan_work_memakai_label_model_bila_valid(app: Any) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return tape_response("llm/chat_plan.json")

    async with mock_client(handler) as client:
        await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
    assert run is not None and run.plan is not None
    labels = {step["action"]: step["label"] for step in run.plan}
    assert labels["measure_format"] == "Mengukur format naskah"
    assert labels["final_approval"] == "Persetujuan Final Peneliti"
    assert labels["read_document"] == "Membaca dokumen"


@pytest.mark.asyncio
async def test_build_proposals_mengisi_proposal_kosong_dari_model(app: Any) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", None), ("UKURAN_HURUF", FONT_PROPOSAL)],
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return tape_response("llm/chat_proposal.json")

    async with mock_client(handler) as client:
        result = await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        filled = await session.get(Finding, ids["finding_ids"][0])
        existing = await session.get(Finding, ids["finding_ids"][1])
        event = await session.scalar(
            sa.select(RunEvent).where(
                RunEvent.run_id == ids["run_id"],
                RunEvent.tool_name == "build_proposals",
            )
        )
    assert filled is not None and existing is not None
    assert filled.proposal == {
        "action": "set_margin",
        "params": {"side": "left", "cm": 3.0},
    }
    assert existing.proposal == FONT_PROPOSAL
    assert event is not None
    assert event.payload["proposed"] == 1


@pytest.mark.asyncio
async def test_build_proposals_mengabaikan_keluaran_tidak_valid(app: Any) -> None:
    ids = await _prepare_run(app, plan=None, findings=[("MARGIN_KIRI", None)])

    def handler(request: httpx.Request) -> httpx.Response:
        body = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": '{"action":"hapus_file","params":{}}',
                    }
                }
            ]
        }
        return httpx.Response(200, json=body)

    async with mock_client(handler) as client:
        result = await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        finding = await session.get(Finding, ids["finding_ids"][0])
    assert finding is not None
    assert finding.proposal is None


@pytest.mark.asyncio
async def test_build_proposals_tanpa_provider_tidak_menyentuh_proposal(app: Any) -> None:
    ids = await _prepare_run(app, plan=None, findings=[("MARGIN_KIRI", None)])

    result = await _invoke(app, ids["run_id"])

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        finding = await session.get(Finding, ids["finding_ids"][0])
    assert finding is not None
    assert finding.proposal is None


@pytest.mark.asyncio
async def test_plan_work_memancarkan_thought_sebelum_plan(app: Any) -> None:
    ids = await _prepare_run(app, plan=None, findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)])

    def handler(request: httpx.Request) -> httpx.Response:
        return tape_response("llm/chat_plan.json")

    async with mock_client(handler) as client:
        await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    async with app.state.session_factory() as session:
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == ids["run_id"]).order_by(RunEvent.seq)
            )
        )
    thought = next(event for event in events if event.type == "thought")
    plan = next(event for event in events if event.type == "plan")
    assert thought.seq < plan.seq
    assert thought.payload["source"] == "plan_work"
    assert thought.payload["planner"] == "model"
    assert isinstance(thought.payload["summary"], str)
    assert "Proposal" not in thought.payload["summary"]


@pytest.mark.asyncio
async def test_plan_work_tanpa_provider_memancarkan_thought_fallback(app: Any) -> None:
    ids = await _prepare_run(app, plan=None, findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)])

    await _invoke(app, ids["run_id"])

    async with app.state.session_factory() as session:
        thought = await session.scalar(
            sa.select(RunEvent).where(
                RunEvent.run_id == ids["run_id"],
                RunEvent.type == "thought",
            )
        )
    assert thought is not None
    assert thought.payload["source"] == "plan_work"
    assert thought.payload["planner"] == "fallback_deterministic"


@pytest.mark.asyncio
async def test_build_proposals_memancarkan_thought_sebelum_usulan(app: Any) -> None:
    ids = await _prepare_run(app, plan=None, findings=[("MARGIN_KIRI", None)])

    def handler(request: httpx.Request) -> httpx.Response:
        return tape_response("llm/chat_proposal.json")

    async with mock_client(handler) as client:
        await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    async with app.state.session_factory() as session:
        thought = await session.scalar(
            sa.select(RunEvent)
            .where(
                RunEvent.run_id == ids["run_id"],
                RunEvent.type == "thought",
            )
            .order_by(RunEvent.seq.desc())
        )
    assert thought is not None
    assert thought.payload["source"] == "build_proposals"
    assert thought.payload["planner"] == "model"
