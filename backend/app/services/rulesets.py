"""Pustaka aturan 2.3: ekstraksi tabel panduan dan penyimpanan ruleset.

Ekstraksi deterministik hanya membaca tabel aturan eksplisit. Prosa bebas tidak
ditebak. Jalur model memakai ``RuleExtractionProvider`` yang disuntikkan; tanpa
provider, panduan tanpa tabel menghasilkan ``RULESET_NOT_FOUND``.
"""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import pdfplumber
import sqlalchemy as sa
from docx import Document as DocxDocument
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    CheckMethod,
    ExtractionStrategy,
    ProposalType,
    Rule,
    Ruleset,
    RulesetStatus,
    Severity,
)
from app.tools.envelope import (
    PARSE_FAILED,
    RULESET_NOT_FOUND,
    UNSUPPORTED_FORMAT,
    ToolError,
)

CODE_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
CATEGORIES = {"format", "struktur", "sitasi", "angka", "administratif"}
METHODS = {item.value for item in CheckMethod}
SEVERITIES = {item.value for item in Severity}
CODE_HEADERS = {"kode", "kode aturan", "code"}
REQUIREMENT_HEADERS = {"ketentuan", "aturan", "requirement", "persyaratan"}
CATEGORY_HEADERS = {"kategori", "category"}
METHOD_HEADERS = {"metode", "metode periksa", "check method", "check_method"}
SEVERITY_HEADERS = {"severity", "tingkat", "tingkat keparahan"}
PARAMS_HEADERS = {"params", "parameter", "parameter aturan"}


@dataclass(frozen=True)
class ExtractedRule:
    """Satu aturan yang lolos validasi sebelum disimpan."""

    code: str
    title: str
    category: str
    requirement: str
    check_method: CheckMethod
    severity: Severity
    guide_page: int | None
    params: dict[str, Any]


@dataclass(frozen=True)
class ExtractionOutcome:
    """Hasil ekstraksi beserta strategi dan peringatan yang aman ditampilkan."""

    rules: list[ExtractedRule]
    strategy: ExtractionStrategy
    warnings: list[str]
    needs_human_review: bool


@dataclass(frozen=True)
class GuideExtraction:
    """Hasil ekstraksi utama beserta aturan pelengkap model bila ada."""

    primary: ExtractionOutcome
    supplementary: ExtractionOutcome | None = None
    supplementary_error: str | None = None


@dataclass(frozen=True)
class GuideTable:
    """Tabel panduan dengan nomor halaman bila sumbernya PDF."""

    page: int | None
    rows: list[list[str]]


class RuleExtractionProvider(Protocol):
    """Antarmuka minimal penyedia model untuk ekstraksi aturan."""

    async def extract_rules(
        self,
        text: str,
        *,
        source_name: str,
    ) -> list[dict[str, Any]]:
        """Kembalikan baris aturan terstruktur dari teks panduan."""
        ...


def normalize_header(value: str) -> str:
    """Rapikan judul kolom agar tahan spasi dan huruf besar-kecil."""
    return " ".join(value.replace("\n", " ").split()).lower()


def _cell(row: list[str], index: int | None) -> str:
    if index is None or index >= len(row):
        return ""
    return " ".join(row[index].split())


def _column_index(headers: list[str], candidates: set[str]) -> int | None:
    for index, header in enumerate(headers):
        if normalize_header(header) in candidates:
            return index
    return None


def _find_columns(rows: list[list[str]]) -> tuple[int | None, ...] | None:
    for row in rows:
        indexes = (
            _column_index(row, CODE_HEADERS),
            _column_index(row, REQUIREMENT_HEADERS),
            _column_index(row, CATEGORY_HEADERS),
            _column_index(row, METHOD_HEADERS),
            _column_index(row, SEVERITY_HEADERS),
            _column_index(row, PARAMS_HEADERS),
        )
        if indexes[0] is not None and indexes[1] is not None:
            return indexes
    return None


def _params(raw: str) -> dict[str, Any]:
    if not raw:
        return {}
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("params bukan objek JSON")
    return parsed


def _row_rule(
    row: list[str],
    indexes: tuple[int | None, ...],
    page: int | None,
) -> ExtractedRule:
    code_index, requirement_index, category_index, method_index, severity_index, params_index = (
        indexes
    )
    code = _cell(row, code_index)
    requirement = _cell(row, requirement_index)
    category = _cell(row, category_index).lower()
    method = _cell(row, method_index).lower()
    severity = _cell(row, severity_index).lower()
    raw_params = _cell(row, params_index)
    if not CODE_PATTERN.fullmatch(code):
        raise ValueError(f"kode {code!r} tidak valid")
    if not requirement:
        raise ValueError("ketentuan kosong")
    if category not in CATEGORIES:
        raise ValueError(f"kategori {category!r} tidak dikenal")
    if method not in METHODS:
        raise ValueError(f"metode {method!r} tidak dikenal")
    if severity not in SEVERITIES:
        raise ValueError(f"severity {severity!r} tidak dikenal")
    try:
        params = _params(raw_params)
    except (json.JSONDecodeError, ValueError) as error:
        raise ValueError("params bukan objek JSON") from error
    return ExtractedRule(
        code=code,
        title=requirement[:200],
        category=category,
        requirement=requirement,
        check_method=CheckMethod(method),
        severity=Severity(severity),
        guide_page=page,
        params=params,
    )


def extract_rules_from_tables(
    tables: list[GuideTable],
) -> tuple[list[ExtractedRule], list[str]]:
    """Validasi baris tabel; baris rusak dilewati dengan peringatan."""
    rules: list[ExtractedRule] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for table in tables:
        columns = _find_columns(table.rows)
        if columns is None:
            continue
        for row in table.rows:
            if not any(cell.strip() for cell in row):
                continue
            if normalize_header(_cell(row, columns[0])) in CODE_HEADERS:
                continue
            try:
                rule = _row_rule(row, columns, table.page)
            except ValueError as error:
                warnings.append(f"Satu baris aturan dilewati: {error}.")
                continue
            if rule.code in seen:
                warnings.append(f"Aturan {rule.code} duplikat; baris kedua dilewati.")
                continue
            seen.add(rule.code)
            rules.append(rule)
    return rules, warnings


def _clean_rows(rows: list[list[str | None]]) -> list[list[str]]:
    return [[" ".join((cell or "").split()) for cell in row] for row in rows]


def _read_pdf(path: Path) -> tuple[list[GuideTable], str]:
    tables: list[GuideTable] = []
    texts: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            texts.append(page.extract_text() or "")
            for raw in page.extract_tables():
                tables.append(GuideTable(page_number, _clean_rows(raw)))
    return tables, "\n".join(texts)


def _read_docx(path: Path) -> tuple[list[GuideTable], str]:
    document = DocxDocument(path)
    tables = [
        GuideTable(
            None,
            [[" ".join(cell.text.split()) for cell in row.cells] for row in table.rows],
        )
        for table in document.tables
    ]
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    return tables, text


def read_guide(path: Path) -> tuple[list[GuideTable], str]:
    """Baca tabel dan teks panduan PDF/DOCX tanpa jaringan."""
    if not path.is_file():
        raise ToolError(RULESET_NOT_FOUND, "Panduan sumber tidak ditemukan.")
    suffix = path.suffix.lower()
    try:
        if suffix == ".pdf":
            return _read_pdf(path)
        if suffix == ".docx":
            return _read_docx(path)
    except ToolError:
        raise
    except Exception as error:  # pdfplumber/docx melempar tipe berbeda saat rusak
        raise ToolError(PARSE_FAILED, "Panduan tidak dapat dibaca.") from error
    raise ToolError(UNSUPPORTED_FORMAT, "Panduan harus berupa berkas PDF atau DOCX.")


def _rules_from_provider_rows(
    rows: list[dict[str, Any]],
    *,
    source_name: str,
) -> tuple[list[ExtractedRule], list[str]]:
    rules: list[ExtractedRule] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for index, row in enumerate(rows, start=1):
        try:
            code = str(row["code"]).strip()
            requirement = str(row.get("requirement") or row.get("title") or "").strip()
            category = str(row["category"]).strip().lower()
            params = row.get("params") or {}
            guide_page = row.get("guide_page")
            if guide_page is not None and (
                isinstance(guide_page, bool) or not isinstance(guide_page, int)
            ):
                raise ValueError("guide_page bukan bilangan bulat")
            if not CODE_PATTERN.fullmatch(code):
                raise ValueError(f"kode {code!r} tidak valid")
            if not requirement:
                raise ValueError("ketentuan kosong")
            if category not in CATEGORIES:
                raise ValueError(f"kategori {category!r} tidak dikenal")
            if not isinstance(params, dict):
                raise ValueError("params bukan objek")
            json.dumps(params)
        except (KeyError, TypeError, ValueError) as error:
            warnings.append(f"Baris model {index} dari {source_name} dilewati: {error}.")
            continue
        if code in seen:
            warnings.append(f"Aturan {code} duplikat; baris model kedua dilewati.")
            continue
        seen.add(code)
        rules.append(
            ExtractedRule(
                code=code,
                title=str(row.get("title") or requirement)[:200],
                category=category,
                requirement=requirement[:2000],
                # Aturan tafsiran model tidak pernah menggugurkan dan selalu
                # ditandai model; nilai dari model tidak dipercaya untuk ini.
                check_method=CheckMethod.MODEL,
                severity=Severity.CATATAN,
                guide_page=guide_page,
                params=params,
            )
        )
    return rules, warnings


def _no_rules_message(base: str, warnings: list[str]) -> str:
    """Sertakan penyebab baris ditolak, tanpa menyalin isi panduan."""
    if not warnings:
        return base
    sample = " ".join(warnings[:3])
    return f"{base} Peringatan: {sample}"


async def _supplementary_outcome(
    text: str,
    *,
    source_name: str,
    provider: RuleExtractionProvider,
) -> tuple[ExtractionOutcome | None, str | None]:
    """Ekstrak aturan pelengkap model; kegagalan dikembalikan sebagai kode aman."""
    try:
        provider_rows = await provider.extract_rules(text, source_name=source_name)
    except ToolError as error:
        code = getattr(provider, "last_error", None) or error.code
        return None, str(code)
    except Exception:
        return None, "extraction_failed"
    model_rules, model_warnings = _rules_from_provider_rows(
        provider_rows,
        source_name=source_name,
    )
    if not model_rules:
        return None, "no_valid_rules"
    return (
        ExtractionOutcome(
            rules=model_rules,
            strategy=ExtractionStrategy.MODEL,
            warnings=model_warnings,
            needs_human_review=True,
        ),
        None,
    )


async def extract_supplementary_rules(
    path: Path,
    *,
    provider: RuleExtractionProvider,
) -> tuple[ExtractionOutcome | None, str | None]:
    """Baca panduan lalu ekstrak aturan pelengkap model tanpa menyimpan."""
    _, text = await asyncio.to_thread(read_guide, path)
    return await _supplementary_outcome(text, source_name=path.name, provider=provider)


async def extract_rules_bundle(
    path: Path,
    *,
    provider: RuleExtractionProvider | None = None,
) -> GuideExtraction:
    """Ekstrak aturan utama dan aturan pelengkap model dari satu panduan.

    Bila panduan memuat tabel, tabel menjadi ruleset deterministik dan model
    hanya menambah ruleset pelengkap ``catatan``/``model``. Bila tabel tidak
    ada, perilaku lama dipertahankan: model menjadi sumber aturan utama.
    """
    tables, text = await asyncio.to_thread(read_guide, path)
    rules, warnings = extract_rules_from_tables(tables)
    if rules:
        primary = ExtractionOutcome(
            rules=rules,
            strategy=ExtractionStrategy.STRUCTURED,
            warnings=warnings,
            needs_human_review=False,
        )
        if provider is None:
            return GuideExtraction(primary)
        supplementary, error = await _supplementary_outcome(
            text,
            source_name=path.name,
            provider=provider,
        )
        return GuideExtraction(primary, supplementary, error)
    if provider is None:
        raise ToolError(
            RULESET_NOT_FOUND,
            _no_rules_message(
                "Pustaka aturan belum tersedia; panduan tidak memuat tabel aturan "
                "yang dapat diparsing.",
                warnings,
            ),
        )
    try:
        provider_rows = await provider.extract_rules(text, source_name=path.name)
    except ToolError:
        raise
    except Exception as error:
        raise ToolError(PARSE_FAILED, "Ekstraksi aturan dengan model gagal.") from error
    model_rules, model_warnings = _rules_from_provider_rows(
        provider_rows,
        source_name=path.name,
    )
    if not model_rules:
        raise ToolError(
            RULESET_NOT_FOUND,
            _no_rules_message(
                "Pustaka aturan belum tersedia; model tidak menghasilkan aturan valid.",
                [*warnings, *model_warnings],
            ),
        )
    primary = ExtractionOutcome(
        rules=model_rules,
        strategy=ExtractionStrategy.MODEL,
        warnings=[*warnings, *model_warnings],
        needs_human_review=True,
    )
    return GuideExtraction(primary)


async def extract_rules(
    path: Path,
    *,
    provider: RuleExtractionProvider | None = None,
) -> ExtractionOutcome:
    """Ekstrak aturan utama; bila tidak ada tabel, coba provider model."""
    bundle = await extract_rules_bundle(path, provider=provider)
    return bundle.primary


async def find_supplementary_ruleset(
    session: AsyncSession,
    *,
    scheme_code: str,
    institution: str,
    year: int,
    proposal_type: ProposalType = ProposalType.PENELITIAN,
    source_document_id: Any,
) -> Ruleset | None:
    """Ruleset pelengkap model terbaru untuk panduan yang sama, bila ada."""
    return await session.scalar(
        sa.select(Ruleset)
        .where(
            Ruleset.scheme_code == scheme_code,
            Ruleset.institution == institution,
            Ruleset.proposal_type == proposal_type,
            Ruleset.year == year,
            Ruleset.source_document_id == source_document_id,
            Ruleset.extraction_strategy == ExtractionStrategy.MODEL,
            Ruleset.status == RulesetStatus.DRAFT,
        )
        .order_by(Ruleset.version.desc())
        .limit(1)
    )


async def find_cached_ruleset(
    session: AsyncSession,
    *,
    scheme_code: str,
    institution: str,
    year: int,
    proposal_type: ProposalType = ProposalType.PENELITIAN,
) -> Ruleset | None:
    """Ruleset non-arsip terbaru untuk satu kombinasi skema/lembaga/jenis/tahun.

    Versi ``active`` selalu didahulukan dari ``draft`` agar hasil model yang
    belum ditinjau tidak menggantikan pustaka yang sudah sah.
    """
    return await session.scalar(
        sa.select(Ruleset)
        .where(
            Ruleset.scheme_code == scheme_code,
            Ruleset.institution == institution,
            Ruleset.proposal_type == proposal_type,
            Ruleset.year == year,
            Ruleset.status != RulesetStatus.ARCHIVED,
        )
        .order_by(
            sa.case((Ruleset.status == RulesetStatus.ACTIVE, 0), else_=1),
            Ruleset.version.desc(),
        )
        .limit(1)
    )


async def load_rules(session: AsyncSession, ruleset_id: Any) -> list[Rule]:
    """Aturan aktif milik satu ruleset, urut kode agar deterministik."""
    statement = (
        sa.select(Rule)
        .where(Rule.ruleset_id == ruleset_id, Rule.is_active.is_(True))
        .order_by(Rule.code)
    )
    return list((await session.scalars(statement)).all())


async def _next_version(
    session: AsyncSession,
    *,
    scheme_code: str,
    institution: str,
    year: int,
    proposal_type: ProposalType = ProposalType.PENELITIAN,
) -> int:
    highest = await session.scalar(
        sa.select(sa.func.max(Ruleset.version)).where(
            Ruleset.scheme_code == scheme_code,
            Ruleset.institution == institution,
            Ruleset.proposal_type == proposal_type,
            Ruleset.year == year,
        )
    )
    return int(highest or 0) + 1


async def archive_current(
    session: AsyncSession,
    *,
    scheme_code: str,
    institution: str,
    year: int,
    proposal_type: ProposalType = ProposalType.PENELITIAN,
) -> None:
    """Arsipkan versi lama sebelum versi baru disimpan."""
    await session.execute(
        sa.update(Ruleset)
        .where(
            Ruleset.scheme_code == scheme_code,
            Ruleset.institution == institution,
            Ruleset.proposal_type == proposal_type,
            Ruleset.year == year,
            Ruleset.status != RulesetStatus.ARCHIVED,
        )
        .values(status=RulesetStatus.ARCHIVED)
        .execution_options(synchronize_session=False)
    )


async def store_ruleset(
    session: AsyncSession,
    *,
    scheme_code: str,
    institution: str,
    year: int,
    guide_document_id: Any,
    outcome: ExtractionOutcome,
    force_refresh: bool,
    proposal_type: ProposalType = ProposalType.PENELITIAN,
) -> Ruleset:
    """Simpan ruleset baru; versi lama diarsipkan bila ``force_refresh``.

    Versi lama hanya diarsipkan bila pengganti langsung aktif. Hasil model
    berstatus ``draft`` dan menunggu tinjauan, jadi pustaka aktif lama tetap
    tersedia sampai pengganti disetujui.
    """
    status = RulesetStatus.DRAFT if outcome.needs_human_review else RulesetStatus.ACTIVE
    if force_refresh and status == RulesetStatus.ACTIVE:
        await archive_current(
            session,
            scheme_code=scheme_code,
            institution=institution,
            year=year,
            proposal_type=proposal_type,
        )
    version = await _next_version(
        session,
        scheme_code=scheme_code,
        institution=institution,
        year=year,
        proposal_type=proposal_type,
    )
    ruleset = Ruleset(
        scheme_code=scheme_code,
        institution=institution,
        proposal_type=proposal_type,
        year=year,
        version=version,
        name=f"Pustaka Aturan {scheme_code} {year}",
        source_document_id=guide_document_id,
        status=status,
        extraction_strategy=outcome.strategy,
        warnings=list(outcome.warnings),
    )
    session.add(ruleset)
    await session.flush()
    session.add_all(
        [
            Rule(
                ruleset_id=ruleset.id,
                code=rule.code,
                title=rule.title,
                category=rule.category,
                requirement=rule.requirement,
                check_method=rule.check_method,
                severity=rule.severity,
                guide_page=rule.guide_page,
                params=rule.params,
            )
            for rule in outcome.rules
        ]
    )
    await session.flush()
    return ruleset


def rule_payload(rule: Rule) -> dict[str, Any]:
    """Bentuk ``Rule`` kontrak §6.0."""
    return {
        "id": str(rule.id),
        "code": rule.code,
        "title": rule.title,
        "category": rule.category,
        "requirement": rule.requirement,
        "check_method": rule.check_method.value,
        "severity": rule.severity.value,
        "guide_page": rule.guide_page,
        "params": rule.params,
    }


def ruleset_payload(
    ruleset: Ruleset,
    *,
    cache_hit: bool,
    strategy: ExtractionStrategy,
) -> dict[str, Any]:
    """Bentuk ``ruleset`` pada keluaran ``build_checklist``."""
    return {
        "id": str(ruleset.id),
        "scheme_code": ruleset.scheme_code,
        "institution": ruleset.institution,
        "proposal_type": ruleset.proposal_type.value,
        "year": ruleset.year,
        "version": ruleset.version,
        "status": ruleset.status.value,
        "extraction_strategy": strategy.value,
        "cache_hit": cache_hit,
    }
