"""Uji node ekstraksi aturan: jalur tabel, model, dan fallback terlihat.

Deterministik tanpa jaringan/model AI; provider model dipalsukan dan panduan
memakai fixture sintetis. Gerbang Persetujuan Final tidak disentuh.
"""

from __future__ import annotations

import hashlib
import json
import socket
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import FIXTURES

from app.agent.nodes.deterministic import ensure_ruleset
from app.db.models import (
    CheckMethod,
    Document,
    DocumentKind,
    ExtractionStrategy,
    Ruleset,
    RulesetStatus,
    Run,
    RunEvent,
    Severity,
)
from app.services.rulesets import load_rules
from app.tools.envelope import PARSE_FAILED, ToolError

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
TABLE_GUIDE = FIXTURES / MANIFEST["guide"]["path"]
PROSE_GUIDE = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ekstraksi aturan dalam uji tidak boleh membuka koneksi jaringan."""

    def blocked_connect(*args: object, **kwargs: object) -> None:
        raise AssertionError("Uji ekstraksi aturan tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked_connect)
    monkeypatch.setattr(socket, "create_connection", blocked_connect)


class FakeProvider:
    """Provider model palsu; sengaja mengembalikan method/severity berbahaya."""

    def __init__(self) -> None:
        self.calls = 0

    async def extract_rules(
        self,
        text: str,
        *,
        source_name: str,
    ) -> list[dict[str, Any]]:
        self.calls += 1
        assert text
        assert source_name
        return [
            {
                "code": "MODEL_RULE",
                "title": "Aturan dari model",
                "requirement": "Aturan ini masih perlu ditinjau manusia.",
                "category": "struktur",
                "check_method": "pasti",
                "severity": "penggugur",
                "guide_page": 1,
                "params": {},
            }
        ]


async def _prepare_run(app: Any, path: Path) -> Any:
    dataset = app.state.dataset
    async with app.state.session_factory() as session:
        session.add(
            Document(
                project_id=dataset.project.id,
                kind=DocumentKind.GUIDE,
                original_filename=path.name,
                mime_type="application/pdf" if path.suffix == ".pdf" else "text/plain",
                size_bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                storage_key=str(path),
                uploaded_by=dataset.owner.id,
            )
        )
        run = await session.get(Run, dataset.run.id)
        assert run is not None
        run.ruleset_id = None
        run.plan = [
            {
                "step": 1,
                "action": "build_checklist",
                "label": "Menyusun daftar periksa",
                "status": "pending",
            }
        ]
        await session.commit()
        return run.id


async def _events(app: Any, run_id: Any) -> list[RunEvent]:
    async with app.state.session_factory() as session:
        return list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )


async def test_ensure_ruleset_memakai_model_saat_panduan_tanpa_tabel(app: Any) -> None:
    run_id = await _prepare_run(app, PROSE_GUIDE)
    provider = FakeProvider()

    await ensure_ruleset(
        app.state.session_factory,
        run_id,
        storage_root=app.state.settings.storage_root or None,
        provider=provider,
    )

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        ruleset = await session.get(Ruleset, run.ruleset_id) if run.ruleset_id else None
        rules = await load_rules(session, ruleset.id) if ruleset is not None else []
    events = await _events(app, run_id)
    assert run.ruleset_id is not None
    assert provider.calls == 1
    assert ruleset is not None
    assert ruleset.status == RulesetStatus.DRAFT
    assert ruleset.extraction_strategy == ExtractionStrategy.MODEL
    assert rules[0].check_method == CheckMethod.MODEL
    assert rules[0].severity == Severity.CATATAN
    plan = {step["action"]: step["status"] for step in run.plan or []}
    assert plan["build_checklist"] == "done"
    results = [
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "build_checklist"
    ]
    assert results[-1].payload["extraction"] == "model"
    assert "reason" not in results[-1].payload
    thoughts = [event for event in events if event.type.value == "thought"]
    assert thoughts[-1].payload["source"] == "build_checklist"
    assert thoughts[-1].payload["planner"] == "model"


async def test_ensure_ruleset_tanpa_provider_menandai_fallback_jujur(app: Any) -> None:
    run_id = await _prepare_run(app, PROSE_GUIDE)

    await ensure_ruleset(
        app.state.session_factory,
        run_id,
        storage_root=app.state.settings.storage_root or None,
    )

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert run is not None
    assert run.ruleset_id is None
    plan = {step["action"]: step["status"] for step in run.plan or []}
    assert plan["build_checklist"] == "skipped"
    events = await _events(app, run_id)
    results = [
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "build_checklist"
    ]
    assert results[-1].payload["status"] == "skipped"
    assert results[-1].payload["extraction"] == "fallback"
    assert results[-1].payload["reason"] == "provider_not_configured"
    thoughts = [event for event in events if event.type.value == "thought"]
    assert thoughts[-1].payload["planner"] == "fallback_deterministic"
    degraded = [
        event
        for event in events
        if event.type.value == "status" and (event.payload or {}).get("kind") == "llm_degraded"
    ]
    assert len(degraded) == 1
    assert degraded[0].payload["code"] == "provider_not_configured"


async def test_ensure_ruleset_model_gagal_mencatat_kode_degradasi(app: Any) -> None:
    run_id = await _prepare_run(app, PROSE_GUIDE)

    class FailingProvider:
        last_error = "UPSTREAM_TIMEOUT"

        async def extract_rules(
            self,
            text: str,
            *,
            source_name: str,
        ) -> list[dict[str, Any]]:
            raise ToolError(PARSE_FAILED, "Ekstraksi aturan dengan model gagal.")

    await ensure_ruleset(
        app.state.session_factory,
        run_id,
        storage_root=app.state.settings.storage_root or None,
        provider=FailingProvider(),
    )

    events = await _events(app, run_id)
    degraded = [
        event
        for event in events
        if event.type.value == "status" and (event.payload or {}).get("kind") == "llm_degraded"
    ]
    assert len(degraded) == 1
    assert degraded[0].payload["code"] == "UPSTREAM_TIMEOUT"


async def test_ensure_ruleset_panduan_bertabel_menyimpan_pelengkap_model(app: Any) -> None:
    run_id = await _prepare_run(app, TABLE_GUIDE)
    provider = FakeProvider()

    await ensure_ruleset(
        app.state.session_factory,
        run_id,
        storage_root=app.state.settings.storage_root or None,
        provider=provider,
    )

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        ruleset = await session.get(Ruleset, run.ruleset_id) if run.ruleset_id else None
        supplementary = await session.scalar(
            sa.select(Ruleset).where(
                Ruleset.extraction_strategy == ExtractionStrategy.MODEL,
                Ruleset.status == RulesetStatus.DRAFT,
            )
        )
        supplementary_rules = (
            await load_rules(session, supplementary.id) if supplementary is not None else []
        )
    events = await _events(app, run_id)
    assert provider.calls == 1
    assert run.ruleset_id is not None
    assert ruleset is not None
    assert ruleset.status == RulesetStatus.ACTIVE
    assert ruleset.extraction_strategy == ExtractionStrategy.STRUCTURED
    assert supplementary is not None
    assert supplementary.id != ruleset.id
    assert supplementary_rules[0].code == "MODEL_RULE"
    assert supplementary_rules[0].check_method == CheckMethod.MODEL
    assert supplementary_rules[0].severity == Severity.CATATAN
    results = [
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "build_checklist"
    ]
    assert results[-1].payload["extraction"] == "table"
    assert results[-1].payload["status"] == "done"
    assert results[-1].payload["supplementary_ruleset_id"] == str(supplementary.id)


async def test_ensure_ruleset_pelengkap_model_gagal_tidak_menggagalkan_pemeriksaan(
    app: Any,
) -> None:
    run_id = await _prepare_run(app, TABLE_GUIDE)

    class FailingProvider:
        last_error = "UPSTREAM_TIMEOUT"

        async def extract_rules(
            self,
            text: str,
            *,
            source_name: str,
        ) -> list[dict[str, Any]]:
            raise ToolError(PARSE_FAILED, "Ekstraksi aturan dengan model gagal.")

    await ensure_ruleset(
        app.state.session_factory,
        run_id,
        storage_root=app.state.settings.storage_root or None,
        provider=FailingProvider(),
    )

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        ruleset = await session.get(Ruleset, run.ruleset_id) if run.ruleset_id else None
    events = await _events(app, run_id)
    degraded = [
        event
        for event in events
        if event.type.value == "status" and (event.payload or {}).get("kind") == "llm_degraded"
    ]
    assert ruleset is not None
    assert ruleset.status == RulesetStatus.ACTIVE
    assert len(degraded) == 1
    assert degraded[0].payload["code"] == "UPSTREAM_TIMEOUT"


async def test_ensure_ruleset_membangun_provider_dari_settings(
    app: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run_id = await _prepare_run(app, PROSE_GUIDE)
    provider = FakeProvider()
    seen: list[Any] = []

    def fake_build(settings: Any) -> FakeProvider:
        seen.append(settings)
        return provider

    monkeypatch.setattr(
        "app.agent.nodes.deterministic.build_rule_extraction_provider",
        fake_build,
    )
    settings = replace(
        app.state.settings,
        llm_base_url="https://contoh.test/v1",
        llm_api_key="kunci-uji",
        llm_model="model-uji",
    )

    await ensure_ruleset(
        app.state.session_factory,
        run_id,
        storage_root=app.state.settings.storage_root or None,
        settings=settings,
    )

    assert seen == [settings]
    assert provider.calls == 1
