"""Alat `write_revision`: tulis DOCX versi baru dari keputusan Persetujuan Final.

Kontrak ``docs/KONTRAK_API.md`` §6.11. Alat ini deterministik dan tidak pernah
menimpa berkas asli: keluaran selalu dokumen baru dengan kunci penyimpanan baru.
Empat aksi format diterapkan (margin, huruf, ukuran, spasi baris);
``normalize_citation_style`` dicatat sebagai peringatan untuk ditinjau manual.
"""

from __future__ import annotations

import hashlib
import io
import re
import time
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from docx import Document as DocxDocument
from docx.shared import Cm, Pt

from app.db.models import (
    Approval,
    ApprovalDecision,
    ApprovalTarget,
    Artifact,
    ArtifactKind,
    Document,
    DocumentKind,
    Finding,
    FindingStatus,
    Revision,
    RevisionStatus,
    Run,
)
from app.services.final_approval import FINAL_APPROVAL_GATE, final_approval_complete
from app.services.revision_payload import InvalidEditPayload, validate_edit_payload
from app.services.storage import (
    remove_storage_file,
    resolve_storage_path,
    write_storage_file,
)
from app.tools.envelope import (
    APPROVAL_REQUIRED,
    DOCUMENT_NOT_FOUND,
    INVALID_INPUT,
    PARSE_FAILED,
    POLICY_VIOLATION,
    UNSUPPORTED_FORMAT,
    ToolError,
    failure,
    success,
)

FORMAT_ACTIONS = frozenset({"set_margin", "set_font_family", "set_font_size", "set_line_spacing"})
MANUAL_ACTIONS = frozenset({"normalize_citation_style"})
MARGIN_FIELDS = {
    "left": ("margin_kiri", "left_margin"),
    "right": ("margin_kanan", "right_margin"),
    "top": ("margin_atas", "top_margin"),
    "bottom": ("margin_bawah", "bottom_margin"),
}
ELEMENT_NAMES = {
    "set_font_family": "jenis_huruf",
    "set_font_size": "ukuran_huruf",
    "set_line_spacing": "spasi_baris",
    "normalize_citation_style": "gaya_sitasi",
}
VERSION_PATTERN = re.compile(r"^v([1-9][0-9]*)$")


def _decimal(value: float, digits: int) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def _section_element(action: str, params: dict[str, Any]) -> str:
    if action == "set_margin":
        return MARGIN_FIELDS[str(params["side"])][0]
    return ELEMENT_NAMES[action]


def _format_number(value: float, suffix: str) -> str:
    text = f"{value:g}"
    return f"{text} {suffix}".strip()


def _next_version_label(base_label: str | None, existing: Iterable[str | None]) -> tuple[int, str]:
    numbers = []
    for label in [base_label, *existing]:
        match = VERSION_PATTERN.fullmatch(label or "")
        if match:
            numbers.append(int(match.group(1)))
    next_number = max(numbers, default=0) + 1
    if next_number < 2:
        next_number = 2
    return next_number, f"v{next_number}"


def _document_paragraphs(document: Any) -> list[Any]:
    """Semua paragraf isi dokumen, termasuk paragraf di dalam tabel."""
    paragraphs = list(document.paragraphs)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                paragraphs.extend(cell.paragraphs)
    return paragraphs


def _paragraph_groups(document: Any) -> list[list[Any]]:
    """Kelompokkan paragraf per bagian dokumen mengikuti batas ``sectPr``."""
    sections = list(document.sections)
    groups: list[list[Any]] = [[] for _ in sections] or [[]]
    index = 0
    for paragraph in document.paragraphs:
        groups[min(index, len(groups) - 1)].append(paragraph)
        p_pr = paragraph._p.pPr
        if p_pr is not None and p_pr.sectPr is not None and index < len(groups) - 1:
            index += 1
    return groups


def _mode(values: Iterable[Any]) -> Any:
    counts: dict[Any, int] = {}
    for value in values:
        if value is None:
            continue
        counts[value] = counts.get(value, 0) + 1
    if not counts:
        return None
    return max(counts, key=lambda key: (counts[key], -list(counts).index(key)))


def _run_font(run: Any, paragraph: Any, attribute: str) -> Any:
    value = getattr(run.font, attribute)
    if value is None:
        style = paragraph.style
        if style is not None and style.font is not None:
            value = getattr(style.font, attribute)
    return value


def _section_font(document: Any, group: list[Any]) -> str | None:
    fonts: list[str] = []
    for paragraph in group:
        for run in paragraph.runs:
            font = _run_font(run, paragraph, "name")
            if font:
                fonts.append(str(font))
    return _mode(fonts)


def _section_font_size(document: Any, group: list[Any]) -> float | None:
    sizes: list[str] = []
    for paragraph in group:
        for run in paragraph.runs:
            size = _run_font(run, paragraph, "size")
            if size is not None:
                sizes.append(str(round(size.pt * 100)))
    mode = _mode(sizes)
    return round(int(mode) / 100, 2) if mode is not None else None


def _section_spacing(group: list[Any]) -> float | None:
    values: list[float] = []
    for paragraph in group:
        value = paragraph.paragraph_format.line_spacing
        if value is None:
            style = paragraph.style
            if style is not None:
                value = style.paragraph_format.line_spacing
        if isinstance(value, int | float):
            values.append(round(float(value), 2))
    return _mode(values)


def _margins_before(document: Any) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []
    for section in document.sections:
        row: dict[str, float] = {}
        for side, (_element, attribute) in MARGIN_FIELDS.items():
            length = getattr(section, attribute)
            row[side] = round(length.cm, 2) if length is not None else 0.0
        rows.append(row)
    return rows


def _apply_margin(document: Any, params: dict[str, Any]) -> None:
    side = str(params["side"])
    length = Cm(float(params["cm"]))
    for section in document.sections:
        setattr(section, MARGIN_FIELDS[side][1], length)


def _apply_font_family(document: Any, family: str) -> None:
    for paragraph in _document_paragraphs(document):
        for run in paragraph.runs:
            run.font.name = family


def _apply_font_size(document: Any, pt: float) -> None:
    for paragraph in _document_paragraphs(document):
        for run in paragraph.runs:
            run.font.size = Pt(pt)


def _apply_line_spacing(document: Any, value: float) -> None:
    for paragraph in _document_paragraphs(document):
        paragraph.paragraph_format.line_spacing = value


async def _load_actions(session: Any, run: Run) -> tuple[list[dict[str, Any]], list[str], int]:
    """Kumpulkan aksi yang disetujui dari temuan dan keputusan Persetujuan Final."""
    if not await final_approval_complete(session, run.id):
        raise ToolError(
            APPROVAL_REQUIRED,
            "Keputusan Persetujuan Final belum lengkap.",
        )

    findings = list(
        await session.scalars(
            sa.select(Finding)
            .where(Finding.run_id == run.id)
            .order_by(Finding.created_at, Finding.id)
        )
    )
    approvals = {
        item.target_id: item
        for item in await session.scalars(
            sa.select(Approval).where(
                Approval.run_id == run.id,
                Approval.gate == FINAL_APPROVAL_GATE,
                Approval.target_type == ApprovalTarget.FINDING,
            )
        )
        if item.target_id is not None
    }
    actions: list[dict[str, Any]] = []
    warnings: list[str] = []
    skipped = 0
    for finding in findings:
        if finding.status not in (FindingStatus.ACCEPTED, FindingStatus.EDITED):
            continue
        approval = approvals.get(finding.id)
        if approval is None:
            raise ToolError(
                APPROVAL_REQUIRED,
                "Temuan yang direvisi belum punya keputusan sah.",
            )
        if finding.status == FindingStatus.EDITED:
            payload = approval.edited_payload
            if payload is None:
                raise ToolError(APPROVAL_REQUIRED, "Keputusan edit tidak memiliki payload.")
        else:
            payload = finding.proposal
        if approval.decision == ApprovalDecision.REJECT:
            continue
        if payload is None:
            warnings.append(f"Temuan {finding.code}: tidak ada usulan otomatis; tinjau manual.")
            skipped += 1
            continue
        raw_action = payload.get("action") if isinstance(payload, dict) else None
        if raw_action not in FORMAT_ACTIONS and raw_action not in MANUAL_ACTIONS:
            warnings.append(
                f"Temuan {finding.code}: usulan {raw_action or 'tanpa aksi'} ditinjau manual."
            )
            skipped += 1
            continue
        try:
            normalized = validate_edit_payload(payload)
        except InvalidEditPayload as error:
            raise ToolError(POLICY_VIOLATION, str(error)) from error
        action = normalized["action"]
        if action in MANUAL_ACTIONS:
            warnings.append(
                f"Temuan {finding.code}: aksi {action} belum dijalankan otomatis; tinjau manual."
            )
            skipped += 1
            continue
        actions.append(
            {
                "finding_id": str(finding.id),
                "confidence": finding.confidence.value,
                "action": action,
                "params": normalized["params"],
            }
        )
    return actions, warnings, skipped


def _apply_actions(
    document: Any,
    actions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Terapkan aksi ke dokumen dan susun diff terstruktur per bagian."""
    margins = _margins_before(document)
    groups = _paragraph_groups(document)
    font_before = [_section_font(document, group) for group in groups]
    size_before = [_section_font_size(document, group) for group in groups]
    spacing_before = [_section_spacing(group) for group in groups]

    changes: list[dict[str, Any]] = []
    for item in actions:
        action = item["action"]
        params = item["params"]
        finding_id = item["finding_id"]
        confidence = item["confidence"]
        if action == "set_margin":
            _apply_margin(document, params)
            side = str(params["side"])
            for index, row in enumerate(margins):
                changes.append(
                    {
                        "finding_id": finding_id,
                        "element": _section_element(action, params),
                        "locator": {"section": index},
                        "before": f"{_decimal(row[side], 2)} cm",
                        "after": f"{_decimal(float(params['cm']), 2)} cm",
                        "confidence": confidence,
                    }
                )
            continue
        for index in range(len(groups)):
            if action == "set_font_family":
                family = str(params["family"])
                before_font = font_before[index]
                before = before_font if before_font else "tidak tersedia"
                after = family
            elif action == "set_font_size":
                pt = float(params["pt"])
                before_size = size_before[index]
                before = _format_number(before_size, "pt") if before_size else "tidak tersedia"
                after = _format_number(pt, "pt")
            else:
                value = float(params["value"])
                before_value = spacing_before[index]
                before = _decimal(before_value, 1) if before_value is not None else "tidak tersedia"
                after = _decimal(value, 1)
            changes.append(
                {
                    "finding_id": finding_id,
                    "element": ELEMENT_NAMES[action],
                    "locator": {"section": index},
                    "before": before,
                    "after": after,
                    "confidence": confidence,
                }
            )
        if action == "set_font_family":
            _apply_font_family(document, str(params["family"]))
        elif action == "set_font_size":
            _apply_font_size(document, float(params["pt"]))
        else:
            _apply_line_spacing(document, float(params["value"]))
    return changes


async def _ensure_revision_artifact(
    session: Any,
    run: Run,
    revision: Revision,
    output_document: Document,
) -> Artifact:
    """Pastikan keluaran revisi dapat ditemukan sebagai artifact DOCX."""
    artifact_id = uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"telisik:revision:{run.id}:{revision.id}",
    )
    artifact = await session.get(Artifact, artifact_id)
    if artifact is None:
        artifact = Artifact(
            id=artifact_id,
            project_id=run.project_id,
            run_id=run.id,
            kind=ArtifactKind.REVISION_DOCX,
            storage_key=output_document.storage_key,
            sha256=output_document.sha256,
            size_bytes=output_document.size_bytes,
            created_at=output_document.created_at,
        )
        session.add(artifact)
        await session.flush()
    return artifact


def _existing_revision_payload(revision: Revision, output_document: Document) -> dict[str, Any]:
    return {
        "revision_id": str(revision.id),
        "output_document_id": str(output_document.id),
        "output_filename": output_document.original_filename,
        "diff": revision.diff or [],
        "warnings": [],
        "skipped_count": revision.skipped_count,
        "warnings_count": revision.warnings_count,
        "original_untouched": True,
    }


async def _resolve_base_document(
    session: Any,
    run: Run,
    document_id: uuid.UUID | None,
) -> Document:
    resolved_id = document_id or run.base_document_id
    if resolved_id is None:
        document = await session.scalar(
            sa.select(Document)
            .where(Document.project_id == run.project_id, Document.kind == DocumentKind.DRAFT)
            .order_by(Document.created_at.desc())
            .limit(1)
        )
    else:
        document = await session.get(Document, resolved_id)
    if document is None or document.project_id != run.project_id:
        raise ToolError(DOCUMENT_NOT_FOUND, "Dokumen draf dasar tidak ditemukan.")
    if document.kind != DocumentKind.DRAFT:
        raise ToolError(INVALID_INPUT, "Dokumen dasar revisi harus berjenis draf.")
    return document


async def write_revision(
    session_factory: Any,
    *,
    run_id: uuid.UUID,
    document_id: uuid.UUID | None = None,
    dry_run: bool = False,
    storage_root: str | Path | None = None,
) -> dict:
    """Tulis berkas DOCX versi baru dan kembalikan amplop hasil alat.

    ``dry_run`` hanya menghitung diff tanpa menulis berkas atau baris basis data.
    """
    started = time.perf_counter()
    try:
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is None:
                raise ToolError("RUN_NOT_FOUND", "Run tidak ditemukan.")
            base = await _resolve_base_document(session, run, document_id)
            if base.mime_type == "application/pdf" or base.original_filename.lower().endswith(
                ".pdf"
            ):
                raise ToolError(
                    UNSUPPORTED_FORMAT,
                    "Revisi otomatis hanya untuk DOCX; PDF tidak diubah. Perbaiki DOCX "
                    "lalu unggah ulang.",
                )

            existing = await session.scalar(
                sa.select(Revision)
                .where(Revision.run_id == run.id)
                .order_by(Revision.created_at.desc())
                .limit(1)
            )
            if existing is not None:
                output = await session.get(Document, existing.output_document_id)
                if output is not None:
                    await _ensure_revision_artifact(session, run, existing, output)
                    await session.commit()
                    return success(
                        "write_revision",
                        _existing_revision_payload(existing, output),
                        started,
                    )

            actions, warnings, skipped = await _load_actions(session, run)
            original_path = resolve_storage_path(base.storage_key, storage_root)
            try:
                original_bytes = original_path.read_bytes()
            except OSError as error:
                raise ToolError(
                    DOCUMENT_NOT_FOUND, "Berkas dokumen draf tidak ditemukan."
                ) from error
            digest_before = hashlib.sha256(original_bytes).hexdigest()
            try:
                document = DocxDocument(io.BytesIO(original_bytes))
            except Exception as error:  # noqa: BLE001 - semua kegagalan parsing DOCX
                raise ToolError(PARSE_FAILED, "Dokumen DOCX tidak dapat dibaca.") from error

            changes = _apply_actions(document, actions)
            if digest_before != hashlib.sha256(original_path.read_bytes()).hexdigest():
                raise ToolError("INTERNAL", "Berkas asli berubah saat revisi ditulis.")

            if dry_run:
                return success(
                    "write_revision",
                    {
                        "revision_id": None,
                        "output_document_id": None,
                        "output_filename": None,
                        "diff": changes,
                        "warnings": warnings,
                        "original_untouched": True,
                    },
                    started,
                )

            existing_labels = list(
                await session.scalars(
                    sa.select(Document.version_label).where(
                        Document.project_id == run.project_id,
                        Document.kind == DocumentKind.DRAFT,
                    )
                )
            )
            _number, label = _next_version_label(base.version_label, existing_labels)
            filename = f"proposal_{label}.docx"
            output_buffer = io.BytesIO()
            document.save(output_buffer)
            output_bytes = output_buffer.getvalue()

            output_id = uuid.uuid4()
            storage_key = f"projects/{run.project_id}/revisions/{output_id}.docx"
            try:
                write_storage_file(storage_key, output_bytes, storage_root)
            except OSError as error:
                raise ToolError("INTERNAL", "Penyimpanan berkas revisi gagal.") from error

            now = datetime.now(UTC)
            output_document = Document(
                id=output_id,
                project_id=run.project_id,
                kind=DocumentKind.DRAFT,
                version_label=label,
                original_filename=filename,
                mime_type=base.mime_type,
                size_bytes=len(output_bytes),
                sha256=hashlib.sha256(output_bytes).hexdigest(),
                storage_key=storage_key,
                uploaded_by=None,
                created_at=now,
            )
            revision = Revision(
                id=uuid.uuid4(),
                project_id=run.project_id,
                run_id=run.id,
                base_document_id=base.id,
                output_document_id=output_id,
                status=RevisionStatus.DRAFT,
                diff=changes,
                skipped_count=skipped,
                warnings_count=len(warnings),
                created_at=now,
            )
            session.add_all([output_document, revision])
            try:
                await session.flush()
                await _ensure_revision_artifact(session, run, revision, output_document)
                await session.commit()
            except Exception:
                await session.rollback()
                remove_storage_file(storage_key, storage_root)
                raise
            return success(
                "write_revision",
                {
                    "revision_id": str(revision.id),
                    "output_document_id": str(output_id),
                    "output_filename": filename,
                    "diff": changes,
                    "warnings": warnings,
                    "skipped_count": skipped,
                    "warnings_count": len(warnings),
                    "original_untouched": True,
                    "base_document_id": str(base.id),
                    "version_label": label,
                },
                started,
            )
    except ToolError as error:
        return failure("write_revision", error, started)


__all__ = ["write_revision"]
