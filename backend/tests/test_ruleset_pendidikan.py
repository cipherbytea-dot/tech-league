"""Uji ruleset Pendidikan (non-sitasi), tiga draf uji, dan perilaku skip sitasi.

Deterministik, tanpa jaringan, tanpa model AI. Draf berasal dari fixtures
sintetis; ruleset berasal dari ``app.services.demo_rulesets``.
"""

from __future__ import annotations

import json
import socket
import uuid
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from conftest import FIXTURES

from app.agent.graph import build_agent_graph, graph_config
from app.agent.nodes.references import verify_references
from app.db.models import (
    CheckMethod,
    CitationStyle,
    ExtractionStrategy,
    Finding,
    Project,
    ProjectStatus,
    ProposalType,
    Reference,
    Rule,
    Ruleset,
    RulesetStatus,
    Run,
    RunEvent,
    RunStatus,
)
from app.services.compliance import check_format_compliance
from app.services.demo_rulesets import DemoRule, ruleset_for_scheme
from app.services.document_text import TextBlock
from app.services.numbers import check_number_blocks, limits_from_rules
from app.tools.check_compliance import check_compliance
from app.tools.check_numbers import check_numbers
from app.tools.crosscheck_citations import crosscheck_citations

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
SCHEME = ruleset_for_scheme("PD-2026")
DRAFTS = {
    item["variant"]: item
    for item in MANIFEST["type_drafts"]
    if item["proposal_type"] == "pendidikan"
}
CITATION_FIXTURE = FIXTURES / "drafts" / "check_cases" / "citation02_apa_dua_arah.docx"
QUERY_ACTIONS = ("query_crossref", "query_openalex", "query_doaj")


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ruleset dan pemeriksaan deterministik tidak boleh membuka soket."""

    original = socket.socket.connect

    def blocked(sock: socket.socket, address: Any, *args: object, **kwargs: object) -> Any:
        host = address[0] if isinstance(address, tuple) else None
        if host in {"127.0.0.1", "::1", "localhost"}:
            return original(sock, address)
        raise AssertionError("Uji ruleset Pendidikan tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


def _clean_measurements() -> dict[str, Any]:
    return {
        "format": "docx",
        "page_count": 8,
        "sections": [
            {
                "index": 0,
                "page_size_cm": {"width": 21.0, "height": 29.7},
                "margins_cm": {"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 4.0},
            }
        ],
        "typography": {"default_font": "Times New Roman", "default_size_pt": 12.0},
        "spacing": [{"section_index": 0, "line_spacing": 1.5}],
    }


def _rule_from_demo(item: DemoRule) -> Rule:
    return Rule(
        id=uuid.uuid4(),
        ruleset_id=uuid.uuid4(),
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


def _rule(code: str) -> Rule:
    item = next(rule for rule in SCHEME.rules if rule.code == code)
    return _rule_from_demo(item)


def _set_margin(side: str, value: float) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["sections"][0]["margins_cm"][side] = value

    return mutate


def _set_typography(key: str, value: object) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["typography"][key] = value

    return mutate


def _set_line_spacing(value: float) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["spacing"][0]["line_spacing"] = value

    return mutate


def _set_page_size(width: float, height: float) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["sections"][0]["page_size_cm"] = {"width": width, "height": height}

    return mutate


def _set_page_count(value: int) -> Any:
    def mutate(measurements: dict[str, Any]) -> None:
        measurements["page_count"] = value

    return mutate


FORMAT_CASES = (
    pytest.param("MARGIN_KIRI_MIN", _set_margin("left", 3.0), id="margin-kiri"),
    pytest.param("MARGIN_KANAN_MIN", _set_margin("right", 2.0), id="margin-kanan"),
    pytest.param("MARGIN_ATAS_MIN", _set_margin("top", 2.0), id="margin-atas"),
    pytest.param("MARGIN_BAWAH_MIN", _set_margin("bottom", 2.0), id="margin-bawah"),
    pytest.param("FONT_SIZE", _set_typography("default_size_pt", 11.0), id="ukuran-huruf"),
    pytest.param("FONT_NAME", _set_typography("default_font", "Arial"), id="jenis-huruf"),
    pytest.param("LINE_SPACING", _set_line_spacing(1.0), id="spasi-baris"),
    pytest.param("PAPER_SIZE", _set_page_size(29.7, 21.0), id="kertas-landscape"),
    pytest.param("MAX_PAGES", _set_page_count(16), id="halaman-berlebih"),
)

TEXT_CASES = (
    pytest.param("REQUIRED_SECTIONS", id="bagian-wajib"),
    pytest.param("CPMK_PRESENT", id="cpmk"),
    pytest.param("ASSESSMENT_PRESENT", id="asesmen"),
    pytest.param("MODULE_PRESENT", id="modul"),
)


def _draft_path(variant: str) -> Path:
    return FIXTURES / DRAFTS[variant]["path"]


NUMBER_CASES = (
    pytest.param(
        ["Durasi pelaksanaan 9 bulan."],
        "DURATION_OVER_LIMIT",
        id="durasi-melebihi",
    ),
    pytest.param(
        ["Tim terdiri atas 5 orang."],
        "MEMBER_COUNT_OUT_OF_RANGE",
        id="anggota-melebihi",
    ),
    pytest.param(
        [
            "Total anggaran yang diajukan Rp12.000.000.",
            "Bahan: Rp4.000.000",
            "Pelatihan: Rp5.000.000",
        ],
        "BUDGET_ITEM_MISMATCH",
        id="rincian-anggaran",
    ),
)


async def _store_ruleset(app: Any, rules: list[Rule]) -> str:
    ruleset = Ruleset(
        id=uuid.uuid4(),
        scheme_code=SCHEME.scheme_code,
        institution=SCHEME.institution,
        proposal_type=SCHEME.proposal_type,
        year=SCHEME.year,
        version=1,
        name=SCHEME.scheme_name,
        status=RulesetStatus.ACTIVE,
        extraction_strategy=ExtractionStrategy.STRUCTURED,
        warnings=[],
    )
    async with app.state.session_factory() as session:
        session.add(ruleset)
        await session.flush()
        for item in rules:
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


async def _add_ruleset(app: Any) -> str:
    return await _store_ruleset(app, [_rule_from_demo(item) for item in SCHEME.rules])


async def _run_checks(app: Any, ruleset_id: str, variant: str) -> tuple[dict, dict]:
    path = _draft_path(variant)
    async with app.state.session_factory() as session:
        compliance = await check_compliance(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: path,
        )
        numbers = await check_numbers(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: path,
            proposal_type="pendidikan",
        )
    return compliance, numbers


async def _prepare_pendidikan_run(
    app: Any,
    *,
    ruleset_id: str | None,
    fixture: Path,
) -> uuid.UUID:
    dataset = app.state.dataset
    draft_path = Path(app.state.settings.storage_root) / dataset.draft_doc.storage_key
    draft_path.parent.mkdir(parents=True, exist_ok=True)
    draft_path.write_bytes(fixture.read_bytes())
    async with app.state.session_factory() as session:
        run = await session.get(Run, dataset.run.id)
        project = await session.get(Project, dataset.project.id)
        assert run is not None and project is not None
        run.status = RunStatus.QUEUED
        run.plan = None
        run.ruleset_id = uuid.UUID(ruleset_id) if ruleset_id else None
        run.base_document_id = dataset.draft_doc.id
        run.penggugur_open = 0
        run.catatan_open = 0
        run.readiness_score = None
        project.proposal_type = ProposalType.PENDIDIKAN
        project.status = ProjectStatus.CHECKING
        project.citation_style = CitationStyle.AUTO
        await session.execute(sa.delete(RunEvent).where(RunEvent.run_id == run.id))
        await session.execute(sa.delete(Finding).where(Finding.run_id == run.id))
        await session.execute(sa.delete(Reference).where(Reference.project_id == project.id))
        await session.commit()
        return run.id


def test_ruleset_pendidikan_minimal_sepuluh_aturan_tanpa_kategori_sitasi() -> None:
    assert SCHEME.proposal_type == ProposalType.PENDIDIKAN
    assert SCHEME.scheme_code == "PD-2026"
    assert len(SCHEME.rules) >= 10
    categories = {rule.category for rule in SCHEME.rules}
    assert "sitasi" not in categories
    assert {"format", "struktur", "angka"} <= categories
    codes = {rule.code for rule in SCHEME.rules}
    assert {
        "REQUIRED_SECTIONS",
        "CPMK_PRESENT",
        "ASSESSMENT_PRESENT",
        "MODULE_PRESENT",
        "MAX_BUDGET",
        "DURATION_MONTHS",
    } <= codes
    assert all(rule.check_method == CheckMethod.PASTI for rule in SCHEME.rules)


def test_tiga_draf_uji_pendidikan_tersedia_di_manifest() -> None:
    assert set(DRAFTS) == {"bersih", "margin", "cpmk_kosong"}
    assert all((FIXTURES / item["path"]).is_file() for item in DRAFTS.values())


@pytest.mark.parametrize(("code", "mutate"), FORMAT_CASES)
def test_aturan_format_pendidikan_menghasilkan_temuan_saat_dilanggar(
    code: str,
    mutate: Any,
) -> None:
    measurements = _clean_measurements()
    mutate(measurements)

    result = check_format_compliance([_rule(code)], measurements)

    assert [item["code"] for item in result["findings"]] == [code]
    assert result["checked_rules"] == 1


@pytest.mark.parametrize("code", TEXT_CASES)
def test_aturan_teks_pendidikan_menghasilkan_temuan_saat_unsur_tidak_ada(code: str) -> None:
    blocks = [TextBlock("Draf singkat tanpa unsur wajib Pendidikan.", 0, None, 0)]

    result = check_format_compliance([_rule(code)], _clean_measurements(), blocks=blocks)

    assert [item["code"] for item in result["findings"]] == [code]
    assert result["findings"][0]["confidence"] == "pasti"
    assert result["findings"][0]["evidence"]["excerpt"] is None


@pytest.mark.asyncio
async def test_draf_pendidikan_bersih_lolos_aturan_non_sitasi(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)

    compliance, numbers = await _run_checks(app, ruleset_id, "bersih")

    assert compliance["ok"] is True
    data = compliance["data"]
    assert data["findings"] == []
    assert data["checked_rules"] >= 10
    assert {item["code"] for item in data["skipped_rules"]} == {
        "MAX_TITLE_WORDS",
        "MAX_BUDGET",
        "DURATION_MONTHS",
        "MAX_TEAM_MEMBERS",
        "BUDGET_CONSISTENCY",
    }
    assert numbers["ok"] is True
    assert numbers["data"]["findings"] == []
    assert numbers["data"]["extracted"]["budget_total"] == 36_000_000
    assert numbers["data"]["extracted"]["budget_ceiling"] == 40_000_000
    assert numbers["data"]["extracted"]["duration_months"] == 6
    assert numbers["data"]["extracted"]["member_count"] == 4


@pytest.mark.asyncio
async def test_draf_pendidikan_margin_menyimpang_menghasilkan_temuan_format(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)

    compliance, numbers = await _run_checks(app, ruleset_id, "margin")

    assert compliance["ok"] is True
    assert [item["code"] for item in compliance["data"]["findings"]] == ["MARGIN_KIRI_MIN"]
    assert numbers["ok"] is True
    assert numbers["data"]["findings"] == []


@pytest.mark.asyncio
async def test_draf_pendidikan_tanpa_cpmk_modul_asesmen_menghasilkan_temuan_teks(
    app: Any,
) -> None:
    ruleset_id = await _add_ruleset(app)

    compliance, numbers = await _run_checks(app, ruleset_id, "cpmk_kosong")

    assert compliance["ok"] is True
    codes = {item["code"] for item in compliance["data"]["findings"]}
    assert codes == {
        "REQUIRED_SECTIONS",
        "CPMK_PRESENT",
        "ASSESSMENT_PRESENT",
        "MODULE_PRESENT",
    }
    assert numbers["ok"] is True
    assert numbers["data"]["findings"] == []


def test_limits_from_rules_pendidikan_memakai_plafon_dan_batas_dari_aturan() -> None:
    rules = [_rule_from_demo(item) for item in SCHEME.rules]

    limits = limits_from_rules(rules, "pendidikan")

    assert limits.budget_ceiling == 40_000_000
    assert limits.duration_limit_months == 6
    assert limits.member_min is None
    assert limits.member_max == 4
    assert limits.proposal_type == "pendidikan"


@pytest.mark.parametrize(("texts", "expected"), NUMBER_CASES)
def test_aturan_angka_pendidikan_menghasilkan_temuan_saat_dilanggar(
    texts: list[str],
    expected: str,
) -> None:
    rules = [_rule_from_demo(item) for item in SCHEME.rules]
    limits = limits_from_rules(rules, "pendidikan")
    blocks = [TextBlock(text, index, None, 0) for index, text in enumerate(texts)]

    result = check_number_blocks(blocks, limits)

    assert [item["code"] for item in result["findings"]] == [expected]
    assert result["findings"][0]["confidence"] == "pasti"


def test_crosscheck_citations_pendidikan_dilewati_jujur() -> None:
    result = crosscheck_citations(
        "draft",
        "apa",
        lambda _document_id: CITATION_FIXTURE,
        citation_required=False,
    )

    assert result["ok"] is True
    data = result["data"]
    assert data["skipped"] is True
    assert data["citations"] == []
    assert data["bibliography"] == []
    assert data["unmatched_citations"] == []
    assert data["uncited_references"] == []


def test_crosscheck_citations_flag_bukan_boolean_ditolak() -> None:
    result = crosscheck_citations(
        "draft",
        "apa",
        lambda _document_id: CITATION_FIXTURE,
        citation_required="ya",  # type: ignore[arg-type]
    )

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"


@pytest.mark.asyncio
async def test_verify_references_pendidikan_menandai_semua_sumber_skipped(app: Any) -> None:
    run_id = await _prepare_pendidikan_run(
        app,
        ruleset_id=None,
        fixture=CITATION_FIXTURE,
    )
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        run.status = RunStatus.RUNNING
        run.plan = [
            {"step": index, "action": action, "label": action, "status": "pending"}
            for index, action in enumerate(QUERY_ACTIONS, start=1)
        ]
        await session.commit()

    checked = await verify_references(
        app.state.session_factory,
        run_id,
        crossref=object(),  # type: ignore[arg-type]
        openalex=object(),  # type: ignore[arg-type]
        doaj=object(),  # type: ignore[arg-type]
        storage_root=str(app.state.settings.storage_root) or None,
    )

    assert checked == 0
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        references = list(await session.scalars(sa.select(Reference)))
    assert run is not None
    statuses = {step["action"]: step["status"] for step in (run.plan or [])}
    assert statuses == {action: "skipped" for action in QUERY_ACTIONS}
    assert references == []


@pytest.mark.asyncio
async def test_graf_pendidikan_melewati_sitasi_dan_referensi_sampai_gerbang(app: Any) -> None:
    ruleset_id = await _add_ruleset(app)
    run_id = await _prepare_pendidikan_run(
        app,
        ruleset_id=ruleset_id,
        fixture=_draft_path("cpmk_kosong"),
    )
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=app.state.settings.storage_root or None,
        crossref=object(),  # type: ignore[arg-type]
        openalex=object(),  # type: ignore[arg-type]
        doaj=object(),  # type: ignore[arg-type]
    )

    result = await graph.ainvoke({"run_id": str(run_id)}, graph_config(run_id))

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        findings = list(await session.scalars(sa.select(Finding).where(Finding.run_id == run_id)))
        references = list(await session.scalars(sa.select(Reference)))
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )
    assert run is not None
    assert run.status == RunStatus.AWAITING_APPROVAL
    plan = {step["action"]: step["status"] for step in (run.plan or [])}
    assert plan["check_compliance"] == "done"
    assert plan["check_numbers"] == "done"
    assert plan["crosscheck_citations"] == "skipped"
    assert all(plan[action] == "skipped" for action in QUERY_ACTIONS)
    assert plan["final_approval"] == "running"
    codes = {item.code for item in findings}
    assert codes == {
        "REQUIRED_SECTIONS",
        "CPMK_PRESENT",
        "ASSESSMENT_PRESENT",
        "MODULE_PRESENT",
    }
    assert run.readiness_score == 20
    assert references == []
    called = [event.tool_name for event in events if event.type.value == "tool_call"]
    assert "crosscheck_citations" not in called
    assert not any(action in called for action in QUERY_ACTIONS)


@pytest.mark.asyncio
async def test_check_numbers_memakai_penimpaan_batas_per_jenis(app: Any) -> None:
    ruleset_id = await _store_ruleset(
        app,
        [
            _rule_from_demo(
                DemoRule(
                    code="MAX_BUDGET",
                    title="Plafon anggaran",
                    category="angka",
                    requirement="Total anggaran maksimum.",
                    check_method=CheckMethod.PASTI,
                    severity=_rule("MAX_BUDGET").severity,
                    guide_page=18,
                    params={
                        "max_idr": 50_000_000,
                        "by_proposal_type": {"pendidikan": {"max_idr": 40_000_000}},
                    },
                )
            )
        ],
    )
    path = FIXTURES / "drafts" / "pengabdian" / "pkm01_bersih.docx"

    async with app.state.session_factory() as session:
        umum = await check_numbers(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: path,
            proposal_type="penelitian",
        )
        pendidikan = await check_numbers(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: path,
            proposal_type="pendidikan",
        )
        invalid = await check_numbers(
            "draft",
            ruleset_id,
            session,
            lambda _document_id: path,
            proposal_type=123,  # type: ignore[arg-type]
        )

    assert umum["ok"] is True
    assert umum["data"]["findings"] == []
    assert pendidikan["ok"] is True
    assert [item["code"] for item in pendidikan["data"]["findings"]] == ["BUDGET_OVER_CEILING"]
    assert invalid["ok"] is False
    assert invalid["error"]["code"] == "INVALID_INPUT"
