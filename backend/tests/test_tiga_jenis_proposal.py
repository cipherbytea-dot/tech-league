"""Uji lintas tiga jenis proposal: manifest draf, draf penelitian, dan state graf.

Deterministik, tanpa jaringan. Draf dan nilai harapan berasal dari fixtures
sintetis yang dibangkitkan ``scripts/generate_fixtures.py``.
"""

from __future__ import annotations

import hashlib
import json
import socket
import uuid
from pathlib import Path
from typing import Any

import pytest
from conftest import FIXTURES

from app.agent.graph import AgentGraphState
from app.db.models import (
    ExtractionStrategy,
    ProposalType,
    Rule,
    Ruleset,
    RulesetStatus,
)
from app.services.demo_rulesets import ruleset_for_scheme
from app.tools.check_compliance import check_compliance
from app.tools.crosscheck_citations import crosscheck_citations

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
TYPE_DRAFTS = MANIFEST["type_drafts"]
PENELITIAN_SCHEME = ruleset_for_scheme("PDP-2026")
PENELITIAN_DRAFTS = {
    item["variant"]: item for item in TYPE_DRAFTS if item["proposal_type"] == "penelitian"
}


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Uji lintas jenis tidak boleh membuka soket."""

    original = socket.socket.connect

    def blocked(sock: socket.socket, address: Any, *args: object, **kwargs: object) -> Any:
        host = address[0] if isinstance(address, tuple) else None
        if host in {"127.0.0.1", "::1", "localhost"}:
            return original(sock, address)
        raise AssertionError("Uji tiga jenis proposal tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def _add_penelitian_ruleset(app: Any) -> str:
    ruleset = Ruleset(
        id=uuid.uuid4(),
        scheme_code=PENELITIAN_SCHEME.scheme_code,
        institution=PENELITIAN_SCHEME.institution,
        proposal_type=ProposalType.PENELITIAN,
        year=PENELITIAN_SCHEME.year,
        version=1,
        name=PENELITIAN_SCHEME.scheme_name,
        status=RulesetStatus.ACTIVE,
        extraction_strategy=ExtractionStrategy.STRUCTURED,
        warnings=[],
    )
    async with app.state.session_factory() as session:
        session.add(ruleset)
        await session.flush()
        for item in PENELITIAN_SCHEME.rules:
            session.add(
                Rule(
                    id=uuid.uuid4(),
                    ruleset_id=ruleset.id,
                    code=item.code,
                    title=item.title,
                    category=item.category,
                    requirement=item.requirement,
                    check_method=item.check_method,
                    severity=item.severity,
                    guide_page=item.guide_page,
                    params=item.params,
                    is_active=True,
                )
            )
        await session.commit()
    return str(ruleset.id)


def test_manifest_memuat_tiga_draf_uji_untuk_setiap_jenis() -> None:
    counts = {
        kind: sum(1 for item in TYPE_DRAFTS if item["proposal_type"] == kind)
        for kind in ("penelitian", "pengabdian", "pendidikan")
    }

    assert counts == {"penelitian": 3, "pengabdian": 3, "pendidikan": 3}
    assert len(TYPE_DRAFTS) == 9
    for item in TYPE_DRAFTS:
        path = FIXTURES / item["path"]
        assert path.is_file()
        assert _sha256(path) == item["sha256"]


def test_state_graf_memuat_jenis_proposal() -> None:
    assert "proposal_type" in AgentGraphState.__annotations__


@pytest.mark.asyncio
async def test_draf_penelitian_bersih_dan_margin_menyimpang(app: Any) -> None:
    ruleset_id = await _add_penelitian_ruleset(app)
    async with app.state.session_factory() as session:
        clean = await check_compliance(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: FIXTURES / PENELITIAN_DRAFTS["bersih"]["path"],
        )
        margin = await check_compliance(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: FIXTURES / PENELITIAN_DRAFTS["margin"]["path"],
        )

    assert clean["ok"] is True
    assert clean["data"]["findings"] == []
    assert margin["ok"] is True
    assert [item["code"] for item in margin["data"]["findings"]] == ["MARGIN_KIRI_MIN"]


@pytest.mark.asyncio
async def test_draf_penelitian_sitasi_dua_arah_menghasilkan_temuan(app: Any) -> None:
    path = FIXTURES / PENELITIAN_DRAFTS["sitasi"]["path"]

    result = crosscheck_citations("draft", "apa", lambda _document_id: path)

    assert result["ok"] is True
    data = result["data"]
    assert [item["raw"] for item in data["unmatched_citations"]] == ["(Hidayat, 2019)"]
    assert [item["raw"] for item in data["uncited_references"]] == [
        "Rahmawati, S. (2020). Pola Pengeluaran Rumah Tangga Pesisir. "
        "Jurnal Fiktif Ekonomi, 12(2), 101-118."
    ]
    assert data.get("skipped") is not True
