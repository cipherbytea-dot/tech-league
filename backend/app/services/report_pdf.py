"""Buat lampiran audit PDF tanpa memuat isi proposal."""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

import reportlab
import sqlalchemy as sa
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Approval,
    Artifact,
    ArtifactKind,
    AuditLog,
    Document,
    Project,
    Reference,
    ReferenceStatus,
    Revision,
    Run,
    User,
)
from app.services.audit import ALLOWED_ACTIONS
from app.services.storage import resolve_storage_path

DISCLAIMER = (
    "Hasil ini alat bantu pemeriksaan awal, bukan keputusan resmi lembaga pemberi proposal."
)
WIB = ZoneInfo("Asia/Jakarta")
NUMERIC_VALUE = re.compile(r"^-?\d+(?:[.,]\d+)?(?:\s*(?:cm|pt))?$")
ELEMENT_LABELS = {
    "margin_kiri": "Margin kiri",
    "margin_kanan": "Margin kanan",
    "margin_atas": "Margin atas",
    "margin_bawah": "Margin bawah",
    "jenis_huruf": "Jenis huruf",
    "ukuran_huruf": "Ukuran huruf",
    "spasi_baris": "Spasi baris",
    "gaya_sitasi": "Gaya sitasi",
}
NAVY = "#002045"
LIGHT_BLUE = "#eaf1ff"
GRID = "#c8d0df"


@dataclass(frozen=True)
class ReportContext:
    """Data ringkas yang diperlukan lampiran audit."""

    project: Project
    base: Document | None
    output: Document | None
    owner: User | None
    reviewer: User | None
    approvals: list[Approval]
    audit_rows: list[AuditLog]
    actors: dict[uuid.UUID, str]
    reference_counts: dict[str, int]


def _register_fonts() -> None:
    font_root = Path(reportlab.__file__).resolve().parent / "fonts"
    registered = set(pdfmetrics.getRegisteredFontNames())
    if "TelisikSans" not in registered:
        pdfmetrics.registerFont(TTFont("TelisikSans", str(font_root / "Vera.ttf")))
    if "TelisikSans-Bold" not in registered:
        pdfmetrics.registerFont(TTFont("TelisikSans-Bold", str(font_root / "VeraBd.ttf")))


def _text(value: Any, maximum: int = 240) -> str:
    raw = "" if value is None else str(value)
    return escape(raw[:maximum])


def _safe_change_value(value: Any) -> str:
    """Hanya nilai format terukur yang boleh masuk PDF."""
    text = str(value or "").strip()
    if text == "tidak tersedia":
        return text
    if NUMERIC_VALUE.fullmatch(text):
        return text
    return "Diubah sesuai keputusan"


def _safe_confidence(value: Any) -> str:
    """Batasi keyakinan pada tiga nilai kontrak."""
    return value if value in {"pasti", "perkiraan", "model"} else "pasti"


def _locator(value: Any) -> str:
    if not isinstance(value, dict):
        return "Tidak tersedia"
    section = value.get("section")
    if not isinstance(section, int):
        return "Tidak tersedia"
    return f"Bagian {section + 1}"


def _style(
    sample: dict[str, ParagraphStyle],
    name: str,
    parent: str,
    **options: Any,
) -> ParagraphStyle:
    """Bentuk gaya paragraf dari sample bawaan ReportLab."""
    return ParagraphStyle(name, parent=sample[parent], **options)


def _header_styles(sample: dict[str, ParagraphStyle]) -> dict[str, ParagraphStyle]:
    return {
        "header": _style(
            sample,
            "TelisikHeader",
            "BodyText",
            fontName="TelisikSans-Bold",
            fontSize=14,
            leading=17,
            textColor=colors.white,
        ),
        "header_meta": _style(
            sample,
            "TelisikHeaderMeta",
            "BodyText",
            fontName="TelisikSans",
            fontSize=7,
            leading=10,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
    }


def _title_styles(sample: dict[str, ParagraphStyle]) -> dict[str, ParagraphStyle]:
    return {
        "project_title": _style(
            sample,
            "TelisikProjectTitle",
            "Title",
            fontName="TelisikSans-Bold",
            fontSize=15,
            leading=19,
            textColor=colors.HexColor(NAVY),
            alignment=TA_LEFT,
            spaceAfter=7,
        ),
        "heading": _style(
            sample,
            "TelisikHeading",
            "Heading2",
            fontName="TelisikSans-Bold",
            fontSize=11,
            leading=14,
            textColor=colors.HexColor(NAVY),
            spaceBefore=9,
            spaceAfter=5,
        ),
    }


def _text_styles(sample: dict[str, ParagraphStyle]) -> dict[str, ParagraphStyle]:
    return {
        "label": _style(
            sample,
            "TelisikLabel",
            "BodyText",
            fontName="TelisikSans",
            fontSize=6.7,
            leading=9,
            textColor=colors.HexColor("#596273"),
        ),
        "body": _style(
            sample,
            "TelisikBody",
            "BodyText",
            fontName="TelisikSans",
            fontSize=8.2,
            leading=11,
            textColor=colors.HexColor("#161c28"),
        ),
        "value": _style(
            sample,
            "TelisikValue",
            "BodyText",
            fontName="TelisikSans-Bold",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor(NAVY),
        ),
        "small": _style(
            sample,
            "TelisikSmall",
            "BodyText",
            fontName="TelisikSans",
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#43474e"),
        ),
    }


def _styles() -> dict[str, ParagraphStyle]:
    sample = getSampleStyleSheet()
    return {
        **_header_styles(sample),
        **_title_styles(sample),
        **_text_styles(sample),
    }


def _table(
    data: list[list[Any]],
    widths: list[float],
    *,
    header: bool = True,
    background: str | None = None,
) -> Table:
    table = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("FONTNAME", (0, 0), (-1, -1), "TelisikSans"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.2),
        ("LEADING", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor(GRID)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9e3f8")),
                ("FONTNAME", (0, 0), (-1, 0), "TelisikSans-Bold"),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor(NAVY)),
            ]
        )
    if background:
        commands.append(("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(background)))
    table.setStyle(TableStyle(commands))
    return table


def _footer(canvas: Any, document: Any) -> None:
    canvas.saveState()
    canvas.setFont("TelisikSans", 6.6)
    canvas.setFillColor(colors.HexColor("#596273"))
    canvas.drawString(1.2 * cm, 0.75 * cm, DISCLAIMER)
    canvas.drawRightString(document.pagesize[0] - 1.2 * cm, 0.75 * cm, f"Halaman {document.page}")
    canvas.restoreState()


def _header(project: Project, run: Run, styles: dict[str, ParagraphStyle]) -> Table:
    left = Paragraph("Telisik — Lampiran Riwayat Audit", styles["header"])
    meta = Paragraph(
        f"ID: {project.id}<br/>{_wib_label(run.finished_at or run.created_at)} WIB",
        styles["header_meta"],
    )
    table = Table([[left, meta]], colWidths=[18.2 * cm, 8.8 * cm], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(NAVY)),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    return table


async def _user_names(session: AsyncSession, user_ids: set[uuid.UUID]) -> dict[uuid.UUID, str]:
    if not user_ids:
        return {}
    rows = await session.scalars(sa.select(User).where(User.id.in_(user_ids)))
    return {row.id: row.full_name for row in rows}


async def _reference_counts(session: AsyncSession, project_id: uuid.UUID) -> dict[str, int]:
    rows = await session.execute(
        sa.select(Reference.status, sa.func.count())
        .where(Reference.project_id == project_id)
        .group_by(Reference.status)
    )
    counts = {status.value: 0 for status in ReferenceStatus}
    for status, count in rows:
        counts[status.value] = int(count)
    return counts


async def _load_approvals(session: AsyncSession, run_id: uuid.UUID) -> list[Approval]:
    rows = await session.scalars(
        sa.select(Approval)
        .where(Approval.run_id == run_id)
        .order_by(Approval.gate, Approval.created_at)
    )
    return list(rows)


async def _load_audit_rows(session: AsyncSession, project_id: uuid.UUID) -> list[AuditLog]:
    rows = await session.scalars(
        sa.select(AuditLog)
        .where(
            AuditLog.project_id == project_id,
            AuditLog.action.in_(ALLOWED_ACTIONS),
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(20)
    )
    return list(rows)


async def _report_context(
    session: AsyncSession,
    project: Project,
    run: Run,
    revision: Revision,
) -> ReportContext:
    """Muat data lampiran tanpa proposal atau catatan bebas."""
    base = await session.get(Document, revision.base_document_id)
    output = await session.get(Document, revision.output_document_id)
    owner = await session.get(User, project.owner_id)
    reviewer = await session.get(User, project.reviewer_id) if project.reviewer_id else None
    approvals = await _load_approvals(session, run.id)
    audit_rows = await _load_audit_rows(session, project.id)
    actor_ids = {row.actor_id for row in approvals if row.actor_id}
    actor_ids.update(row.actor_id for row in audit_rows if row.actor_id)
    actors = await _user_names(session, actor_ids)
    counts = await _reference_counts(session, project.id)
    return ReportContext(
        project,
        base,
        output,
        owner,
        reviewer,
        approvals,
        audit_rows,
        actors,
        counts,
    )


def _identity_rows(context: ReportContext, styles: dict[str, ParagraphStyle]) -> list[list[Any]]:
    project = context.project
    base_label = context.base.version_label if context.base else "Tidak tersedia"
    output_label = context.output.version_label if context.output else "Tidak tersedia"
    filename = context.output.original_filename if context.output else "Tidak tersedia"
    return [
        [
            Paragraph("Skema", styles["label"]),
            Paragraph("Institusi", styles["label"]),
            Paragraph("Pengusul", styles["label"]),
            Paragraph("Peninjau", styles["label"]),
        ],
        [
            Paragraph(_text(project.scheme_name), styles["value"]),
            Paragraph(_text(project.institution), styles["value"]),
            Paragraph(
                _text(context.owner.full_name if context.owner else "Tidak tersedia"),
                styles["value"],
            ),
            Paragraph(
                _text(context.reviewer.full_name if context.reviewer else "Belum ditugaskan"),
                styles["value"],
            ),
        ],
        [
            Paragraph("Versi dokumen", styles["label"]),
            Paragraph("Berkas efektif", styles["label"]),
            Paragraph("Dokumen", styles["label"]),
            Paragraph("Status", styles["label"]),
        ],
        [
            Paragraph(_text(f"{base_label} → {output_label}"), styles["value"]),
            Paragraph(_text(filename), styles["body"]),
            Paragraph(
                _text(
                    "PDF"
                    if context.output and context.output.mime_type == "application/pdf"
                    else "Word (DOCX)"
                    if context.output
                    else "Tidak tersedia"
                ),
                styles["small"],
            ),
            Paragraph(_text(context.project.status.value), styles["value"]),
        ],
    ]


def _identity_section(context: ReportContext, styles: dict[str, ParagraphStyle]) -> list[Any]:
    title = Paragraph(_text(context.project.title), styles["project_title"])
    table = _table(
        _identity_rows(context, styles),
        [6.8 * cm, 6.8 * cm, 6.8 * cm, 6.8 * cm],
        header=False,
        background=LIGHT_BLUE,
    )
    return [Paragraph("Identitas Proposal", styles["heading"]), title, table, Spacer(1, 0.1 * cm)]


def _summary_section(
    context: ReportContext,
    run: Run,
    styles: dict[str, ParagraphStyle],
) -> list[Any]:
    heading = Paragraph("1. Ringkasan Kepatuhan", styles["heading"])
    rows = [
        [
            Paragraph("Penggugur terbuka", styles["label"]),
            Paragraph(str(run.penggugur_open), styles["value"]),
            Paragraph("Catatan terbuka", styles["label"]),
            Paragraph(str(run.catatan_open), styles["value"]),
        ],
        [
            Paragraph("Skor kesiapan", styles["label"]),
            Paragraph(str(run.readiness_score or 0), styles["value"]),
            Paragraph("Status pustaka", styles["label"]),
            Paragraph(
                _text(
                    f"{context.reference_counts.get('verified', 0)} terverifikasi · "
                    f"{context.reference_counts.get('review', 0)} perlu ditinjau · "
                    f"{context.reference_counts.get('problem', 0)} bermasalah"
                ),
                styles["body"],
            ),
        ],
    ]
    table = _table(rows, [5.2 * cm, 8.3 * cm, 5.2 * cm, 8.3 * cm], header=False)
    return [heading, table, Spacer(1, 0.1 * cm)]


def _changes_section(
    context: ReportContext,
    revision: Revision,
    styles: dict[str, ParagraphStyle],
) -> list[Any]:
    base_label = context.base.version_label if context.base else revision.base_document_id.hex[:8]
    output_label = (
        context.output.version_label if context.output else revision.output_document_id.hex[:8]
    )
    heading = Paragraph(
        f"2. Daftar Perubahan yang Disetujui ({base_label} → {output_label})",
        styles["heading"],
    )
    rows: list[list[Any]] = [
        [
            Paragraph("Unsur", styles["body"]),
            Paragraph("Sebelum", styles["body"]),
            Paragraph("Sesudah", styles["body"]),
            Paragraph("Lokasi", styles["body"]),
            Paragraph("Keyakinan", styles["body"]),
        ]
    ]
    for change in revision.diff or []:
        element = str(change.get("element") or "unknown")
        label = ELEMENT_LABELS.get(element, "Unsur format")
        rows.append(
            [
                Paragraph(_text(label, 100), styles["small"]),
                Paragraph(_text(_safe_change_value(change.get("before")), 100), styles["small"]),
                Paragraph(_text(_safe_change_value(change.get("after")), 100), styles["small"]),
                Paragraph(_text(_locator(change.get("locator")), 100), styles["small"]),
                Paragraph(_text(_safe_confidence(change.get("confidence")), 40), styles["small"]),
            ]
        )
    if len(rows) == 1:
        rows.append([Paragraph("Tidak ada perubahan format tercatat.", styles["small"])] + [""] * 4)
    table = _table(rows, [6.0 * cm, 5.2 * cm, 5.2 * cm, 5.2 * cm, 5.4 * cm])
    return [heading, table, Spacer(1, 0.1 * cm)]


def _gate1_decision_row(
    gate1: list[Approval],
    context: ReportContext,
    styles: dict[str, ParagraphStyle],
) -> list[Any]:
    counts = {
        "accept": sum(row.decision.value == "accept" for row in gate1),
        "edit": sum(row.decision.value == "edit" for row in gate1),
        "reject": sum(row.decision.value == "reject" for row in gate1),
    }
    actor = context.actors.get(gate1[0].actor_id, "Pengusul")
    decision = (
        f"{counts['accept']} diterima · {counts['edit']} disunting · {counts['reject']} ditolak"
    )
    return [
        Paragraph("Gerbang 1", styles["small"]),
        Paragraph(_text(decision), styles["small"]),
        Paragraph(_text(actor), styles["small"]),
        Paragraph(_text(_wib_label(gate1[0].created_at)), styles["small"]),
    ]


def _gate2_decision_row(
    gate2: list[Approval],
    context: ReportContext,
    styles: dict[str, ParagraphStyle],
) -> list[Any]:
    row = gate2[0]
    return [
        Paragraph("Gerbang 2", styles["small"]),
        Paragraph(_text(row.decision.value), styles["small"]),
        Paragraph(_text(context.actors.get(row.actor_id, "Peninjau")), styles["small"]),
        Paragraph(_text(_wib_label(row.created_at)), styles["small"]),
    ]


def _decisions_section(context: ReportContext, styles: dict[str, ParagraphStyle]) -> list[Any]:
    heading = Paragraph("3. Keputusan Persetujuan", styles["heading"])
    gate1 = [row for row in context.approvals if row.gate == 1]
    gate2 = [row for row in context.approvals if row.gate == 2]
    rows: list[list[Any]] = [
        [
            Paragraph("Tahap", styles["body"]),
            Paragraph("Keputusan", styles["body"]),
            Paragraph("Pelaku", styles["body"]),
            Paragraph("Waktu", styles["body"]),
        ]
    ]
    if gate1:
        rows.append(_gate1_decision_row(gate1, context, styles))
    if gate2:
        rows.append(_gate2_decision_row(gate2, context, styles))
    if len(rows) == 1:
        rows.append([Paragraph("Belum ada keputusan tersimpan.", styles["small"])] + [""] * 3)
    table = _table(rows, [4.0 * cm, 9.0 * cm, 7.0 * cm, 7.0 * cm])
    return [heading, table, Spacer(1, 0.1 * cm)]


def _activity_section(context: ReportContext, styles: dict[str, ParagraphStyle]) -> list[Any]:
    heading = Paragraph("4. Jejak Aktivitas", styles["heading"])
    subtitle = Paragraph(
        "Catatan aktivitas hanya memuat aksi, aktor, waktu, dan angka atau ID aman.",
        styles["small"],
    )
    rows: list[list[Any]] = [
        [
            Paragraph("Waktu", styles["body"]),
            Paragraph("Aksi", styles["body"]),
            Paragraph("Pelaku", styles["body"]),
        ]
    ]
    for row in context.audit_rows:
        actor = (
            context.actors.get(row.actor_id, "Sistem Telisik") if row.actor_id else "Sistem Telisik"
        )
        rows.append(
            [
                Paragraph(_text(_wib_label(row.created_at)), styles["small"]),
                Paragraph(_text(row.action, 80), styles["small"]),
                Paragraph(_text(actor), styles["small"]),
            ]
        )
    if len(rows) == 1:
        rows.append([Paragraph("Belum ada aktivitas tersimpan.", styles["small"])] + [""] * 2)
    table = _table(rows, [7.0 * cm, 10.0 * cm, 10.0 * cm])
    return [heading, subtitle, table]


async def render_audit_report(
    session: AsyncSession,
    project: Project,
    run: Run,
    revision: Revision,
) -> bytes:
    """Render PDF ringkasan proyek, perubahan, persetujuan, dan aktivitas."""
    _register_fonts()
    styles = _styles()
    context = await _report_context(session, project, run, revision)
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=1.2 * cm,
        leftMargin=1.2 * cm,
        topMargin=1.0 * cm,
        bottomMargin=1.2 * cm,
        title=f"Lampiran Riwayat Audit - {project.title}",
        author="Telisik",
    )
    story: list[Any] = [_header(project, run, styles), Spacer(1, 0.3 * cm)]
    story.extend(_identity_section(context, styles))
    story.extend(_summary_section(context, run, styles))
    story.extend(_changes_section(context, revision, styles))
    story.extend(_decisions_section(context, styles))
    story.extend(_activity_section(context, styles))
    story.extend(
        [Spacer(1, 0.2 * cm), Paragraph(f"Penafian: {_text(DISCLAIMER)}", styles["small"])]
    )
    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()


def _wib_label(value: datetime) -> str:
    moment = value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    return moment.astimezone(WIB).strftime("%d %b %Y, %H:%M")


def _write_report_file(storage_key: str, data: bytes, storage_root: str | Path | None) -> Path:
    """Tulis PDF secara atomik agar retry setelah crash tidak gagal FileExistsError."""
    target = resolve_storage_path(storage_key, storage_root)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_bytes(data)
        temporary.replace(target)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    return target


async def save_report_artifact(
    session: AsyncSession,
    project: Project,
    run: Run,
    data: bytes,
    *,
    storage_root: str | Path | None = None,
) -> Artifact:
    """Simpan PDF sebagai artifact ``report_pdf``."""
    artifact_id = uuid.uuid5(uuid.NAMESPACE_URL, f"telisik:report:{run.id}")
    storage_key = f"projects/{project.id}/artifacts/{artifact_id}.pdf"
    _write_report_file(storage_key, data, storage_root)
    artifact = Artifact(
        id=artifact_id,
        project_id=project.id,
        run_id=run.id,
        kind=ArtifactKind.REPORT_PDF,
        storage_key=storage_key,
        sha256=hashlib.sha256(data).hexdigest(),
        size_bytes=len(data),
        created_at=datetime.now(UTC),
    )
    try:
        session.add(artifact)
        await session.flush()
    except BaseException:
        try:
            resolve_storage_path(storage_key, storage_root).unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return artifact
