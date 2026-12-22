"""Uji node AI graf agen: plan_work dan build_proposals.

Seluruh uji tanpa jaringan; transport httpx dipalsukan dan respons model dibaca
dari ``fixtures/llm/``. Invarian gerbang Persetujuan Final tidak berubah.
"""

from __future__ import annotations

import json
import logging
import socket
import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
import sqlalchemy as sa
from conftest import mock_client, tape_response

from app.agent.graph import build_agent_graph, graph_config
from app.agent.nodes.plan import (
    CANONICAL_ESTIMATED_MS,
    CANONICAL_PLAN_STEPS,
    DEFAULT_GOAL,
    resolve_goal,
)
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
    assert events[0].payload["planner"] == "fallback_deterministic"
    assert events[0].payload["reason"] == "provider_not_configured"
    assert all(step["reason"] == "" for step in run.plan)
    assert [step["estimated_ms"] for step in run.plan] == [
        CANONICAL_ESTIMATED_MS[action] for action, _ in CANONICAL_PLAN_STEPS
    ]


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
async def test_plan_work_menerima_rencana_model_valid(app: Any) -> None:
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
        plan_event = await session.scalar(
            sa.select(RunEvent).where(
                RunEvent.run_id == ids["run_id"],
                RunEvent.type == "plan",
            )
        )
    assert run is not None and run.plan is not None
    assert [step["action"] for step in run.plan] == [
        action for action, _ in CANONICAL_PLAN_STEPS
    ]
    labels = {step["action"]: step["label"] for step in run.plan}
    assert labels["measure_format"] == "Mengukur format naskah"
    assert labels["final_approval"] == "Persetujuan Final Peneliti"
    assert run.plan[0]["reason"] == "Membaca isi draf sebelum diukur."
    assert {step["action"]: step["estimated_ms"] for step in run.plan} == {
        action: CANONICAL_ESTIMATED_MS[action] for action, _ in CANONICAL_PLAN_STEPS
    }
    assert plan_event is not None
    assert plan_event.payload["planner"] == "model"
    assert "reason" not in plan_event.payload


@pytest.mark.asyncio
async def test_plan_work_membuang_langkah_tidak_valid(
    app: Any,
    caplog: pytest.LogCaptureFixture,
) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )
    body = {
        "steps": [
            {"action": "measure_format", "label": "Terlalu awal", "reason": "x"},
            {"action": "read_document", "label": "Membaca dokumen", "reason": "awal"},
            {"action": "hapus_file", "label": "Hapus", "reason": "x"},
            {"action": "measure_format", "label": "Mengukur format", "reason": "setelah baca"},
            {"action": "check_compliance", "label": "Patuh", "reason": "tanpa daftar periksa"},
            {"action": "query_crossref", "label": "Crossref", "reason": "tanpa pustaka"},
            {"action": "final_approval", "label": "Persetujuan Final", "reason": "gerbang"},
        ],
        "notes": "Rencana uji pembersihan.",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        content = json.dumps(body)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": content}}]},
        )

    with caplog.at_level(logging.INFO, logger="telisik.agent.plan"):
        async with mock_client(handler) as client:
            await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
    assert run is not None and run.plan is not None
    assert [step["action"] for step in run.plan] == [
        action for action, _ in CANONICAL_PLAN_STEPS
    ]
    messages = "\n".join(record.getMessage() for record in caplog.records)
    assert "action_tidak_dikenal" in messages
    assert "missing_read_document:measure_format" in messages
    assert "missing_build_checklist:check_compliance" in messages
    assert "no_references:query_crossref" in messages


@pytest.mark.asyncio
async def test_plan_work_menerima_estimated_ms_valid_dari_model(app: Any) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )
    body = {
        "steps": [
            {
                "action": "read_document",
                "label": "Membaca dokumen",
                "reason": "Awal.",
                "estimated_ms": 1234,
            },
            {
                "action": "final_approval",
                "label": "Persetujuan Final",
                "reason": "Gerbang.",
                "estimated_ms": 0,
            },
        ],
        "notes": "Rencana dengan estimasi model.",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        content = json.dumps(body)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": content}}]},
        )

    async with mock_client(handler) as client:
        await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
    assert run is not None and run.plan is not None
    estimates = {step["action"]: step["estimated_ms"] for step in run.plan}
    assert estimates["read_document"] == 1234
    assert estimates["final_approval"] == 0
    assert estimates["measure_format"] == CANONICAL_ESTIMATED_MS["measure_format"]


@pytest.mark.asyncio
async def test_plan_work_membuang_estimated_ms_tidak_valid(
    app: Any,
    caplog: pytest.LogCaptureFixture,
) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )
    body = {
        "steps": [
            {
                "action": "read_document",
                "label": "Membaca dokumen",
                "reason": "Awal.",
                "estimated_ms": "cepat",
            },
            {
                "action": "measure_format",
                "label": "Mengukur format",
                "reason": "Setelah baca.",
                "estimated_ms": -5,
            },
            {
                "action": "final_approval",
                "label": "Persetujuan Final",
                "reason": "Gerbang.",
            },
        ],
        "notes": "Rencana dengan estimasi tidak valid.",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        content = json.dumps(body)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": content}}]},
        )

    with caplog.at_level(logging.INFO, logger="telisik.agent.plan"):
        async with mock_client(handler) as client:
            await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
    assert run is not None and run.plan is not None
    estimates = {step["action"]: step["estimated_ms"] for step in run.plan}
    assert estimates["read_document"] == CANONICAL_ESTIMATED_MS["read_document"]
    assert estimates["measure_format"] == CANONICAL_ESTIMATED_MS["measure_format"]
    messages = "\n".join(record.getMessage() for record in caplog.records)
    assert "estimated_ms_tidak_valid:read_document" in messages
    assert "estimated_ms_tidak_valid:measure_format" in messages


@pytest.mark.asyncio
async def test_plan_work_tanpa_provider_fallback_dengan_alasan(app: Any) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )

    await _invoke(app, ids["run_id"])

    async with app.state.session_factory() as session:
        plan_event = await session.scalar(
            sa.select(RunEvent).where(
                RunEvent.run_id == ids["run_id"],
                RunEvent.type == "plan",
            )
        )
    assert plan_event is not None
    payload = plan_event.payload
    assert payload["planner"] == "fallback_deterministic"
    assert payload["reason"] == "provider_not_configured"
    assert payload["plan"][0]["action"] == "read_document"
    assert payload["plan"][-1]["action"] == "final_approval"
    assert all(step["reason"] == "" for step in payload["plan"])


@pytest.mark.asyncio
async def test_plan_work_mengirim_goal_ke_prompt(app: Any) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        assert run is not None
        run.goal = "Fokus memeriksa margin dan sitasi."
        await session.commit()
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return tape_response("llm/chat_plan.json")

    async with mock_client(handler) as client:
        await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    assert len(captured) == 1
    body = json.loads(captured[0].content)
    prompt_text = "\n".join(str(message.get("content", "")) for message in body["messages"])
    assert "Fokus memeriksa margin dan sitasi." in prompt_text
    assert "Jenis proposal: penelitian" in prompt_text
    assert "Katalog alat:" in prompt_text
    assert "read_document" in prompt_text


def test_resolve_goal_memakai_urutan_run_proyek_default() -> None:
    assert resolve_goal("Goal run", "Goal proyek") == "Goal run"
    assert resolve_goal("", "Goal proyek") == "Goal proyek"
    assert resolve_goal("   ", None) == DEFAULT_GOAL


@pytest.mark.asyncio
async def test_plan_work_provider_gagal_mencatat_degradasi(app: Any) -> None:
    ids = await _prepare_run(
        app,
        plan=None,
        findings=[("MARGIN_KIRI", MARGIN_PROPOSAL)],
    )

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        result = await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        run = await session.get(Run, ids["run_id"])
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(
                    RunEvent.run_id == ids["run_id"],
                    RunEvent.type == "status",
                )
            )
        )
    degraded = [event for event in events if (event.payload or {}).get("kind") == "llm_degraded"]
    assert run is not None and run.plan is not None
    assert run.plan[0]["action"] == "read_document"
    assert len(degraded) == 1
    assert degraded[0].payload["degraded"] is True
    assert degraded[0].payload["code"] == "UPSTREAM_TIMEOUT"


@pytest.mark.asyncio
async def test_plan_work_provider_benar_tidak_mencatat_degradasi(app: Any) -> None:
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
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(
                    RunEvent.run_id == ids["run_id"],
                    RunEvent.type == "status",
                )
            )
        )
    assert [event for event in events if (event.payload or {}).get("kind") == "llm_degraded"] == []


@pytest.mark.asyncio
async def test_build_proposals_mengisi_proposal_kosong_dari_model(app: Any) -> None:
    existing_plan = [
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
        plan=existing_plan,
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
    assert event.message == "Usulan perbaikan disusun."
    assert event.payload["proposed"] == 1
    async with app.state.session_factory() as session:
        degraded = await session.scalar(
            sa.select(sa.func.count())
            .select_from(RunEvent)
            .where(
                RunEvent.run_id == ids["run_id"],
                RunEvent.type == "status",
            )
        )
    assert degraded == 0


@pytest.mark.asyncio
async def test_build_proposals_model_gagal_mencatat_degradasi_dan_tetap_selesai(
    app: Any,
) -> None:
    existing = [
        {"step": 1, "action": "check_compliance", "label": "Periksa", "status": "done"},
        {
            "step": 2,
            "action": "final_approval",
            "label": "Persetujuan Final",
            "status": "running",
        },
    ]
    ids = await _prepare_run(app, plan=existing, findings=[("MARGIN_KIRI", None)])

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        result = await _invoke(app, ids["run_id"], reasoning=_reasoning(client))

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        finding = await session.get(Finding, ids["finding_ids"][0])
        events = list(
            await session.scalars(sa.select(RunEvent).where(RunEvent.run_id == ids["run_id"]))
        )
    degraded = [event for event in events if (event.payload or {}).get("kind") == "llm_degraded"]
    proposal_event = next(
        event
        for event in events
        if event.type == "tool_result" and event.tool_name == "build_proposals"
    )
    assert finding is not None and finding.proposal is None
    assert len(degraded) == 1
    assert degraded[0].payload["code"] == "UPSTREAM_TIMEOUT"
    assert proposal_event.message == "Usulan perbaikan disusun."
    assert proposal_event.payload["proposed"] == 0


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
