"""Uji hitung mundur WIB, skor kesiapan, dan respons proyek."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from conftest import auth_headers
from httpx import AsyncClient

from app.services.run_view import (
    days_remaining_wib,
    deadline_label,
    deadline_state,
    readiness_score,
)

NOW = datetime(2026, 12, 13, 8, 30, tzinfo=UTC)
DEADLINE = datetime(2026, 12, 26, 16, 59, tzinfo=UTC)


def test_sisa_hari_memakai_pembulatan_ke_atas() -> None:
    assert days_remaining_wib(DEADLINE, NOW) == 14


def test_tenggat_lewat_menghasilkan_nol_atau_negatif() -> None:
    assert days_remaining_wib(NOW, DEADLINE) <= 0


def test_label_tenggat_dalam_wib() -> None:
    assert deadline_label(DEADLINE) == "26 Des 2026, 23.59 WIB"
    assert deadline_label(datetime(2027, 1, 8, 16, 59, tzinfo=UTC)) == ("08 Jan 2027, 23.59 WIB")


def test_tenggat_null_menghasilkan_null() -> None:
    assert days_remaining_wib(None, NOW) is None
    assert deadline_label(None) is None
    assert deadline_state(None) is None


def test_skor_kesiapan_dijepit() -> None:
    assert readiness_score(0, 0) == 100
    assert readiness_score(3, 5) == 15
    assert readiness_score(10, 10) == 0


@pytest.mark.asyncio
async def test_detail_proyek_untuk_panel(app: Any, client: AsyncClient) -> None:
    dataset = app.state.dataset
    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}",
        headers=auth_headers(app, dataset.owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(dataset.project.id)
    assert "reviewer" not in body
    assert body["latest_run_id"] == str(dataset.run.id)
    assert body["penggugur_open"] == 3
    assert body["readiness_score"] == 15
    assert len(body["documents"]) == 1
    assert body["documents"][0]["version_label"] == "v1"
    assert body["documents"][0]["kind"] == "draft"
    assert body["deadline_label"].endswith("WIB")


@pytest.mark.asyncio
async def test_proyek_pengguna_lain_dilarang(
    app: Any,
    client: AsyncClient,
) -> None:
    dataset = app.state.dataset
    response = await client.get(
        f"/api/v1/projects/{dataset.project.id}",
        headers=auth_headers(app, dataset.outsider),
    )

    assert response.status_code == 403
