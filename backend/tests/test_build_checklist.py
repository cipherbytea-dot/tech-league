"""Uji pustaka aturan 2.3: ekstraksi, penyimpanan, cache, dan versi.

Seluruh uji berjalan tanpa jaringan. Nilai harapan dibaca dari manifest
sintetis; panduan nyata tidak pernah dipanggil keluar.
"""

from __future__ import annotations

import hashlib
import json
import socket
import uuid
from pathlib import Path
from typing import Any

import httpx
import pytest
import sqlalchemy as sa
from conftest import FIXTURES, mock_client, tape_response
from docx import Document as DocxDocument

from app.db.models import (
    CheckMethod,
    Document,
    DocumentKind,
    ExtractionStrategy,
    Ruleset,
    RulesetStatus,
    Severity,
)
from app.services.reasoning import LLMRuleExtractionProvider, ReasoningProvider
from app.services.rulesets import (
    extract_rules,
    load_rules,
    split_guidance_chunks,
)
from app.tools.build_checklist import build_checklist
from app.tools.envelope import PARSE_FAILED, ToolError

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
GUIDE_PATH = FIXTURES / MANIFEST["guide"]["path"]
GUIDE_RULES = MANIFEST["guide"]["rule_table"]["rules"]
PAYLOAD = {
    "scheme_code": "HIBAT-PEMULA-2027",
    "institution": "Universitas Contoh",
    "year": 2027,
    "guide_document_id": None,
    "force_refresh": False,
}


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pustaka aturan tidak boleh membuka koneksi jaringan luar.

    Soket loopback tetap diizinkan karena event loop Windows membuat
    ``socketpair`` lewat ``127.0.0.1`` saat fixture async disiapkan.
    """
    original_connect = socket.socket.connect
    original_create_connection = socket.create_connection
    loopback = {"127.0.0.1", "::1", "localhost"}

    def is_loopback(address: object) -> bool:
        return isinstance(address, tuple) and len(address) >= 1 and address[0] in loopback

    def guarded_connect(self: socket.socket, address: object) -> None:
        if is_loopback(address):
            return original_connect(self, address)
        raise AssertionError("Uji pustaka aturan tidak boleh membuka jaringan.")

    def guarded_create_connection(
        address: tuple[str, int], *args: object, **kwargs: object
    ) -> socket.socket:
        if is_loopback(address):
            return original_create_connection(address, *args, **kwargs)
        raise AssertionError("Uji pustaka aturan tidak boleh membuka jaringan.")

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def _add_guide(
    app: Any,
    path: Path = GUIDE_PATH,
    *,
    kind: DocumentKind = DocumentKind.GUIDE,
) -> Document:
    dataset = app.state.dataset
    async with app.state.session_factory() as session:
        document = Document(
            project_id=dataset.project.id,
            kind=kind,
            original_filename=path.name,
            mime_type="application/pdf" if path.suffix == ".pdf" else "text/plain",
            size_bytes=path.stat().st_size,
            sha256=_digest(path),
            storage_key=str(path),
            uploaded_by=dataset.owner.id,
        )
        session.add(document)
        await session.commit()
        return document


def _payload(document: Document | None = None, **changes: Any) -> dict[str, Any]:
    value = dict(PAYLOAD)
    value["guide_document_id"] = str(document.id) if document is not None else None
    value.update(changes)
    return value


def _without_ids(rule: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in rule.items() if key != "id"}


def _must_not_read(_document: Document) -> Path:
    raise AssertionError("Cache hit tidak boleh membaca panduan.")


@pytest.mark.asyncio
async def test_structured_guide_extracts_all_manifest_rules(app: Any) -> None:
    document = await _add_guide(app)
    async with app.state.session_factory() as session:
        result = await build_checklist(
            session,
            _payload(document),
            resolve_guide=lambda _document: GUIDE_PATH,
        )

    assert result["ok"] is True
    assert result["tool"] == "build_checklist"
    assert result["meta"]["cached"] is False
    assert result["data"]["ruleset"]["extraction_strategy"] == "structured"
    assert result["data"]["ruleset"]["cache_hit"] is False
    assert result["data"]["ruleset"]["status"] == "active"
    assert result["data"]["needs_human_review"] is False
    assert result["data"]["warnings"] == []
    actual = sorted(
        (_without_ids(rule) for rule in result["data"]["rules"]),
        key=lambda rule: rule["code"],
    )
    assert actual == sorted(GUIDE_RULES, key=lambda rule: rule["code"])


@pytest.mark.asyncio
async def test_second_call_uses_cache_without_extraction(app: Any) -> None:
    document = await _add_guide(app)
    payload = _payload(document)

    async with app.state.session_factory() as session:
        first = await build_checklist(
            session,
            payload,
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        second = await build_checklist(
            session,
            payload,
            resolve_guide=_must_not_read,
        )
        count = await session.scalar(sa.select(sa.func.count()).select_from(Ruleset))

    assert first["ok"] is True
    assert second["ok"] is True
    assert second["meta"]["cached"] is True
    assert second["data"]["ruleset"]["cache_hit"] is True
    assert second["data"]["ruleset"]["extraction_strategy"] == "cached"
    assert second["data"]["ruleset"]["version"] == 1
    assert second["data"]["rules"] == first["data"]["rules"]
    assert count == 1


@pytest.mark.asyncio
async def test_ruleset_key_is_isolated_by_institution_and_year(app: Any) -> None:
    document = await _add_guide(app)

    async with app.state.session_factory() as session:
        first = await build_checklist(
            session,
            _payload(document),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        other = await build_checklist(
            session,
            _payload(document, institution="Universitas Lain"),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        next_year = await build_checklist(
            session,
            _payload(document, year=2028),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        count = await session.scalar(sa.select(sa.func.count()).select_from(Ruleset))

    assert first["data"]["ruleset"]["version"] == 1
    assert other["data"]["ruleset"]["version"] == 1
    assert other["data"]["ruleset"]["institution"] == "Universitas Lain"
    assert next_year["data"]["ruleset"]["version"] == 1
    assert next_year["data"]["ruleset"]["year"] == 2028
    assert count == 3


@pytest.mark.asyncio
async def test_force_refresh_archives_old_and_increments_version(app: Any) -> None:
    document = await _add_guide(app)

    async with app.state.session_factory() as session:
        first = await build_checklist(
            session,
            _payload(document),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        refreshed = await build_checklist(
            session,
            _payload(document, force_refresh=True),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        old_id = uuid.UUID(first["data"]["ruleset"]["id"])
        old = await session.get(Ruleset, old_id)
        statuses = (
            await session.scalars(sa.select(Ruleset.status).order_by(Ruleset.version))
        ).all()

    assert refreshed["ok"] is True
    assert refreshed["data"]["ruleset"]["version"] == 2
    assert refreshed["data"]["ruleset"]["cache_hit"] is False
    assert old is not None
    assert old.status == RulesetStatus.ARCHIVED
    assert statuses == [RulesetStatus.ARCHIVED, RulesetStatus.ACTIVE]


@pytest.mark.asyncio
async def test_missing_ruleset_and_guide_returns_ruleset_not_found(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await build_checklist(session, _payload(None))

    assert result["ok"] is False
    assert result["error"]["code"] == "RULESET_NOT_FOUND"
    assert result["meta"]["cached"] is False


@pytest.mark.asyncio
async def test_unknown_guide_document_returns_document_not_found(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await build_checklist(
            session,
            _payload(None, guide_document_id=str(uuid.uuid4())),
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "DOCUMENT_NOT_FOUND"


@pytest.mark.asyncio
async def test_non_guide_document_is_invalid_input(app: Any) -> None:
    document = await _add_guide(app, kind=DocumentKind.DRAFT)
    async with app.state.session_factory() as session:
        result = await build_checklist(session, _payload(document))

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"


@pytest.mark.asyncio
async def test_guide_without_rule_table_returns_ruleset_not_found(app: Any) -> None:
    path = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"
    document = await _add_guide(app, path)
    async with app.state.session_factory() as session:
        result = await build_checklist(
            session,
            _payload(document),
            resolve_guide=lambda _document: path,
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "RULESET_NOT_FOUND"


@pytest.mark.asyncio
async def test_invalid_year_is_rejected_before_database(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await build_checklist(session, _payload(None, year="2027"))

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"


class FakeProvider:
    """Provider model palsu; mencatat berapa kali dipanggil."""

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
                "check_method": "model",
                "severity": "catatan",
                "guide_page": 1,
                "params": {},
            },
            {
                "code": "kode-tidak-valid",
                "requirement": "Baris ini harus dilewati.",
                "category": "struktur",
                "check_method": "model",
                "severity": "catatan",
            },
        ]


@pytest.mark.asyncio
async def test_model_fallback_saves_draft_for_human_review(app: Any) -> None:
    path = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"
    document = await _add_guide(app, path)
    provider = FakeProvider()
    payload = _payload(document)

    async with app.state.session_factory() as session:
        first = await build_checklist(
            session,
            payload,
            resolve_guide=lambda _document: path,
            provider=provider,
        )
        second = await build_checklist(
            session,
            payload,
            resolve_guide=lambda _document: path,
            provider=provider,
        )

    assert first["ok"] is True
    assert first["data"]["ruleset"]["extraction_strategy"] == "model"
    assert first["data"]["ruleset"]["status"] == "draft"
    assert first["data"]["needs_human_review"] is True
    assert len(first["data"]["rules"]) == 1
    assert first["data"]["warnings"]
    assert second["meta"]["cached"] is True
    assert second["data"]["needs_human_review"] is True
    assert second["data"]["warnings"] == first["data"]["warnings"]
    assert provider.calls == 1


@pytest.mark.asyncio
async def test_model_refresh_does_not_archive_active_library(app: Any) -> None:
    structured = await _add_guide(app)
    prose_path = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"
    prose = await _add_guide(app, prose_path)
    payload = _payload(structured)

    async with app.state.session_factory() as session:
        active = await build_checklist(
            session,
            payload,
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        draft = await build_checklist(
            session,
            _payload(prose, force_refresh=True),
            resolve_guide=lambda _document: prose_path,
            provider=FakeProvider(),
        )
        cached = await build_checklist(
            session,
            payload,
            resolve_guide=_must_not_read,
        )
        old = await session.get(Ruleset, uuid.UUID(active["data"]["ruleset"]["id"]))

    assert draft["data"]["ruleset"]["status"] == "draft"
    assert draft["data"]["ruleset"]["version"] == 2
    assert old is not None
    assert old.status == RulesetStatus.ACTIVE
    assert cached["data"]["ruleset"]["id"] == active["data"]["ruleset"]["id"]
    assert cached["data"]["ruleset"]["status"] == "active"


@pytest.mark.asyncio
async def test_extraction_is_deterministic() -> None:
    first = await extract_rules(GUIDE_PATH)
    second = await extract_rules(GUIDE_PATH)

    assert first == second


@pytest.mark.asyncio
async def test_docx_rule_table_has_no_page_number(tmp_path: Path) -> None:
    document = DocxDocument()
    table = document.add_table(rows=2, cols=6)
    headers = ("Kode", "Ketentuan", "Kategori", "Metode", "Severity", "Params")
    values = ("DOCX_RULE", "Aturan dari DOCX.", "format", "pasti", "catatan", "{}")
    for index, value in enumerate(headers):
        table.rows[0].cells[index].text = value
    for index, value in enumerate(values):
        table.rows[1].cells[index].text = value
    path = tmp_path / "panduan.docx"
    document.save(path)

    outcome = await extract_rules(path)

    assert outcome.strategy == ExtractionStrategy.STRUCTURED
    assert outcome.rules[0].code == "DOCX_RULE"
    assert outcome.rules[0].guide_page is None


@pytest.mark.asyncio
async def test_cached_draft_is_not_promoted_without_review(app: Any) -> None:
    path = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"
    document = await _add_guide(app, path)
    payload = _payload(document)
    async with app.state.session_factory() as session:
        created = await build_checklist(
            session,
            payload,
            resolve_guide=lambda _document: path,
            provider=FakeProvider(),
        )
        ruleset = await session.get(Ruleset, uuid.UUID(created["data"]["ruleset"]["id"]))
        rules = await load_rules(session, ruleset.id) if ruleset else []

    assert ruleset is not None
    assert ruleset.status == RulesetStatus.DRAFT
    assert rules[0].check_method == CheckMethod.MODEL
    assert rules[0].severity == Severity.CATATAN


@pytest.mark.asyncio
async def test_ruleset_key_is_isolated_by_proposal_type(app: Any) -> None:
    document = await _add_guide(app)

    async with app.state.session_factory() as session:
        penelitian = await build_checklist(
            session,
            _payload(document, proposal_type="penelitian"),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        pengabdian = await build_checklist(
            session,
            _payload(document, proposal_type="pengabdian"),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        count = await session.scalar(sa.select(sa.func.count()).select_from(Ruleset))

    assert penelitian["data"]["ruleset"]["proposal_type"] == "penelitian"
    assert pengabdian["data"]["ruleset"]["proposal_type"] == "pengabdian"
    assert pengabdian["data"]["ruleset"]["version"] == 1
    assert pengabdian["data"]["ruleset"]["cache_hit"] is False
    assert count == 2


@pytest.mark.asyncio
async def test_unknown_proposal_type_is_invalid_input(app: Any) -> None:
    async with app.state.session_factory() as session:
        result = await build_checklist(
            session,
            _payload(proposal_type="bisnis"),
            resolve_guide=lambda _document: GUIDE_PATH,
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "INVALID_INPUT"


async def _no_sleep(seconds: float) -> None:
    return None


def _llm_provider(client: httpx.AsyncClient) -> LLMRuleExtractionProvider:
    return LLMRuleExtractionProvider(
        ReasoningProvider(
            base_url="https://contoh.test/v1",
            api_key="kunci-uji",
            model="model-uji",
            timeout=60.0,
            client=client,
            sleep=_no_sleep,
        )
    )


@pytest.mark.asyncio
async def test_llm_extraction_provider_mengisi_draft_model(app: Any) -> None:
    path = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"
    document = await _add_guide(app, path)

    def handler(request: httpx.Request) -> httpx.Response:
        return tape_response("llm/chat_extract_rules.json")

    async with mock_client(handler) as client:
        async with app.state.session_factory() as session:
            result = await build_checklist(
                session,
                _payload(document),
                resolve_guide=lambda _document: path,
                provider=_llm_provider(client),
            )

    assert result["ok"] is True
    assert result["data"]["ruleset"]["extraction_strategy"] == "model"
    assert result["data"]["ruleset"]["status"] == "draft"
    assert result["data"]["needs_human_review"] is True
    assert [rule["code"] for rule in result["data"]["rules"]] == ["MARGIN_KIRI"]
    # Model sempat mengembalikan pasti/penggugur; sistem wajib memaksa model/catatan.
    assert result["data"]["rules"][0]["check_method"] == CheckMethod.MODEL
    assert result["data"]["rules"][0]["severity"] == Severity.CATATAN


@pytest.mark.asyncio
async def test_llm_extraction_gagal_memetakan_parse_failed(app: Any) -> None:
    path = FIXTURES / "drafts" / "format_cases" / "pdf01_bersih.pdf"
    document = await _add_guide(app, path)

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("habis waktu", request=request)

    async with mock_client(handler) as client:
        async with app.state.session_factory() as session:
            result = await build_checklist(
                session,
                _payload(document),
                resolve_guide=lambda _document: path,
                provider=_llm_provider(client),
            )

    assert result["ok"] is False
    assert result["error"]["code"] == "PARSE_FAILED"


@pytest.mark.asyncio
async def test_cache_tanpa_scheme_code_cocok_lewat_jenis_dan_institusi(app: Any) -> None:
    document = await _add_guide(app)

    async with app.state.session_factory() as session:
        created = await build_checklist(
            session,
            _payload(document),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        cached = await build_checklist(
            session,
            _payload(
                document,
                scheme_code="",
                institution="Universitas Contoh",
                year=2027,
                proposal_type="penelitian",
            ),
            resolve_guide=_must_not_read,
        )

    assert created["ok"] is True
    assert cached["ok"] is True
    assert cached["meta"]["cached"] is True
    assert cached["data"]["ruleset"]["id"] == created["data"]["ruleset"]["id"]
    assert cached["data"]["ruleset"]["cache_hit"] is True


@pytest.mark.asyncio
async def test_cache_tanpa_scheme_code_tidak_mencocokkan_jenis_lain(app: Any) -> None:
    document = await _add_guide(app)

    async with app.state.session_factory() as session:
        created = await build_checklist(
            session,
            _payload(document, proposal_type="penelitian"),
            resolve_guide=lambda _document: GUIDE_PATH,
        )
        other = await build_checklist(
            session,
            _payload(document, scheme_code="", proposal_type="pengabdian"),
            resolve_guide=lambda _document: GUIDE_PATH,
        )

    assert created["ok"] is True
    assert other["ok"] is True
    assert other["data"]["ruleset"]["id"] != created["data"]["ruleset"]["id"]
    assert other["data"]["ruleset"]["proposal_type"] == "pengabdian"
    assert other["data"]["ruleset"]["cache_hit"] is False


def _write_long_guide(path: Path) -> None:
    document = DocxDocument()
    document.add_paragraph("A" * 6000)
    document.add_paragraph("B" * 6000)
    document.save(path)


class ChunkProvider:
    """Provider palsu yang mengembalikan kode berbeda per bagian."""

    def __init__(self, *, fail_on: int | None = None, fail_all: bool = False) -> None:
        self.calls: list[tuple[str, str]] = []
        self._fail_on = fail_on
        self._fail_all = fail_all

    async def extract_rules(
        self,
        text: str,
        *,
        source_name: str,
    ) -> list[dict[str, Any]]:
        self.calls.append((text, source_name))
        if self._fail_all or self._fail_on == len(self.calls):
            raise ToolError(PARSE_FAILED, "bagian gagal")
        return [
            {
                "code": f"CHUNK_{len(self.calls)}",
                "title": "Aturan bagian",
                "requirement": "Aturan ini masih perlu ditinjau manusia.",
                "category": "struktur",
                "check_method": "model",
                "severity": "catatan",
                "guide_page": 1,
                "params": {},
            }
        ]


def test_split_guidance_chunks_menjaga_urutan_dan_batas() -> None:
    chunks = split_guidance_chunks("SATU " * 20 + "\n\n" + "DUA " * 20, limit=50)

    assert len(chunks) >= 2
    assert all(len(chunk) <= 50 for chunk in chunks)
    assert chunks[0].startswith("SATU")
    assert chunks[-1].endswith("DUA")


def test_split_guidance_chunks_memotong_kata_panjang() -> None:
    chunks = split_guidance_chunks("X" * 25, limit=10)

    assert [len(chunk) for chunk in chunks] == [10, 10, 5]


@pytest.mark.asyncio
async def test_extract_rules_memecah_panduan_panjang_per_bagian(tmp_path: Path) -> None:
    path = tmp_path / "panduan-panjang.docx"
    _write_long_guide(path)
    provider = ChunkProvider()

    outcome = await extract_rules(path, provider=provider)

    assert outcome.strategy is ExtractionStrategy.MODEL
    assert len(provider.calls) == 2
    assert all(len(text) <= 10_000 for text, _ in provider.calls)
    assert [rule.code for rule in outcome.rules] == ["CHUNK_1", "CHUNK_2"]
    assert provider.calls[0][1].endswith("bagian 1/2")


@pytest.mark.asyncio
async def test_extract_rules_kegagalan_sebagian_mempertahankan_bagian_lain(
    tmp_path: Path,
) -> None:
    path = tmp_path / "panduan-panjang.docx"
    _write_long_guide(path)
    provider = ChunkProvider(fail_on=2)

    outcome = await extract_rules(path, provider=provider)

    assert [rule.code for rule in outcome.rules] == ["CHUNK_1"]
    assert outcome.needs_human_review is True
    assert any("Bagian 2 dari 2 gagal" in warning for warning in outcome.warnings)


@pytest.mark.asyncio
async def test_extract_rules_semua_bagian_gagal_mengangkat_parse_failed(
    tmp_path: Path,
) -> None:
    path = tmp_path / "panduan-panjang.docx"
    _write_long_guide(path)

    with pytest.raises(ToolError) as caught:
        await extract_rules(path, provider=ChunkProvider(fail_all=True))

    assert caught.value.code == PARSE_FAILED


@pytest.mark.asyncio
async def test_extract_rules_panduan_ber_tabel_tidak_memanggil_model(tmp_path: Path) -> None:
    document = DocxDocument()
    table = document.add_table(rows=2, cols=6)
    headers = ("Kode", "Ketentuan", "Kategori", "Metode", "Severity", "Params")
    values = ("TABLE_ONLY", "Aturan dari tabel.", "format", "pasti", "catatan", "{}")
    for index, value in enumerate(headers):
        table.rows[0].cells[index].text = value
    for index, value in enumerate(values):
        table.rows[1].cells[index].text = value
    path = tmp_path / "panduan-tabel.docx"
    document.save(path)
    provider = ChunkProvider()

    outcome = await extract_rules(path, provider=provider)

    assert outcome.strategy is ExtractionStrategy.STRUCTURED
    assert [rule.code for rule in outcome.rules] == ["TABLE_ONLY"]
    assert provider.calls == []
