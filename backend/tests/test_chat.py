"""Uji percakapan Ruang Kerja dan pemicu run ulang dari chat."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import auth_headers
from httpx import AsyncClient

from app.db.models import (
    ChatMessage,
    ExtractionStrategy,
    Project,
    ProjectStatus,
    Ruleset,
    RulesetStatus,
    Run,
    RunStatus,
)
from app.services.chat import (
    ChatDecision,
    clean_message,
    fallback_decision,
    parse_decision,
)


def test_parse_decision_memvalidasi_aksi_dan_membatasi_goal() -> None:
    decision = parse_decision(
        {"reply": " Siap. ", "goal": "  Fokus  ", "action": "start_run"},
        current_goal="Lama",
        message="Mulai",
        has_run=False,
    )
    assert decision == ChatDecision(reply="Siap.", goal="Fokus", action="start_run")


def test_parse_decision_menolak_aksi_tak_dikenal_dan_mengoreksi_arah() -> None:
    assert (
        parse_decision(
            {"reply": "Ok", "goal": "Baru", "action": "hapus"},
            current_goal="Lama",
            message="Hapus",
            has_run=False,
        ).action
        == "none"
    )
    assert (
        parse_decision(
            {"reply": "Ok", "goal": "Baru", "action": "rerun"},
            current_goal="Lama",
            message="Ulangi",
            has_run=False,
        ).action
        == "start_run"
    )


def test_fallback_deterministik_memakai_pesan_sebagai_goal() -> None:
    decision = fallback_decision(
        message="  Periksa  margin  dan sitasi  ",
        current_goal="Lama",
        has_run=False,
    )
    assert decision.goal == "Periksa margin dan sitasi"
    assert decision.action == "none"
    assert "Mulai Pemeriksaan" in decision.reply


def test_clean_message_menolak_pesan_kosong() -> None:
    with pytest.raises(ValueError):
        clean_message("   \n  ")


@pytest.mark.asyncio
async def test_pemilik_menyimpan_dan_membaca_percakapan(app: Any, client: AsyncClient) -> None:
    owner = app.state.dataset.owner
    project = app.state.dataset.project
    headers = auth_headers(app, owner)

    posted = await client.post(
        f"/api/v1/projects/{project.id}/chat",
        json={"message": "Fokuskan pemeriksaan pada margin."},
        headers=headers,
    )
    assert posted.status_code == 201, posted.text
    body = posted.json()
    assert body["action"] == "none"
    assert body["run_id"] is None
    assert body["goal"] == "Fokuskan pemeriksaan pada margin."
    assert body["user_message"]["role"] == "user"
    assert body["assistant_message"]["role"] == "assistant"

    listed = await client.get(
        f"/api/v1/projects/{project.id}/chat",
        headers=headers,
    )
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert [item["role"] for item in items] == ["user", "assistant"]
    assert items[0]["created_at"] <= items[1]["created_at"]


@pytest.mark.asyncio
async def test_pengguna_lain_tidak_dapat_mengakses_chat(app: Any, client: AsyncClient) -> None:
    project = app.state.dataset.project
    response = await client.get(
        f"/api/v1/projects/{project.id}/chat",
        headers=auth_headers(app, app.state.dataset.outsider),
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_chat_dengan_aksi_rerun_memulai_run_baru(
    app: Any,
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_decision(*_args: Any, **_kwargs: Any) -> ChatDecision:
        return ChatDecision(
            reply="Saya jalankan pemeriksaan ulang.",
            goal="Periksa ulang sitasi dan margin.",
            action="rerun",
        )

    monkeypatch.setattr("app.api.routes.chat.decide_chat", fake_decision)
    monkeypatch.setattr("app.api.routes.chat.schedule_if_needed", lambda *_a, **_k: None)

    async with app.state.session_factory() as session:
        active = await session.get(Run, app.state.dataset.run.id)
        assert active is not None
        active.status = RunStatus.CANCELLED
        row = await session.get(Project, app.state.dataset.project.id)
        assert row is not None
        row.status = ProjectStatus.SUBMITTED
        row.deadline_at = None
        session.add(
            Ruleset(
                id=uuid.uuid4(),
                scheme_code=row.scheme_code,
                institution=row.institution,
                year=2026,
                version=1,
                name="Aturan Uji Chat",
                status=RulesetStatus.ACTIVE,
                extraction_strategy=ExtractionStrategy.STRUCTURED,
            )
        )
        await session.commit()

    response = await client.post(
        f"/api/v1/projects/{app.state.dataset.project.id}/chat",
        json={"message": "Hasil masih kurang. Periksa ulang sitasi dan margin."},
        headers=auth_headers(app, app.state.dataset.owner),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["action"] == "rerun"
    assert body["run_id"] is not None
    assert body["goal"] == "Periksa ulang sitasi dan margin."

    async with app.state.session_factory() as session:
        new_run = await session.get(Run, uuid.UUID(body["run_id"]))
        assert new_run is not None and new_run.status == RunStatus.QUEUED
        assert new_run.goal == "Periksa ulang sitasi dan margin."
        row = await session.get(Project, app.state.dataset.project.id)
        assert row is not None and row.status == ProjectStatus.CHECKING
        count = await session.scalar(
            sa.select(sa.func.count())
            .select_from(ChatMessage)
            .where(ChatMessage.project_id == row.id)
        )
        assert count == 2
