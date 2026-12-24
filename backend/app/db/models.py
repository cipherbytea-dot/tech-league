"""Model tabel pelacakan, pustaka aturan, dan verifikasi referensi.

Tabel dibuat bertahap mengikuti subfase PLAN. Tabel lain dari
``docs/KONTRAK_API.md`` §4.3 menyusul pada subfasenya masing-masing.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


class Role(StrEnum):
    PENELITI = "peneliti"


class CitationStyle(StrEnum):
    APA = "apa"
    IEEE = "ieee"
    AUTO = "auto"


class ProposalType(StrEnum):
    """Jenis proposal akademik yang dilayani Telisik."""

    PENELITIAN = "penelitian"
    PENGABDIAN = "pengabdian"
    PENDIDIKAN = "pendidikan"


class ProjectStatus(StrEnum):
    DRAFT = "draft"
    CHECKING = "checking"
    NEEDS_REVISION = "needs_revision"
    SUBMITTED = "submitted"
    ARCHIVED = "archived"


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RunEventType(StrEnum):
    PLAN = "plan"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    FINDING = "finding"
    GATE = "gate"
    STATUS = "status"
    ERROR = "error"
    THOUGHT = "thought"


class DocumentKind(StrEnum):
    GUIDE = "guide"
    DRAFT = "draft"
    ENDORSEMENT = "endorsement"


class RulesetStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class ExtractionStrategy(StrEnum):
    LIBRARY = "library"
    CACHED = "cached"
    STRUCTURED = "structured"
    MODEL = "model"
    MANUAL_PENDING = "manual_pending"


class CheckMethod(StrEnum):
    PASTI = "pasti"
    PERKIRAAN = "perkiraan"
    MODEL = "model"


class Confidence(StrEnum):
    PASTI = "pasti"
    PERKIRAAN = "perkiraan"
    MODEL = "model"


class Severity(StrEnum):
    PENGGUGUR = "penggugur"
    CATATAN = "catatan"


class FindingStatus(StrEnum):
    OPEN = "open"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EDITED = "edited"
    FIXED = "fixed"


class ApprovalDecision(StrEnum):
    ACCEPT = "accept"
    REJECT = "reject"
    EDIT = "edit"


class ApprovalTarget(StrEnum):
    FINDING = "finding"
    REVISION = "revision"
    PACKAGE = "package"


class RevisionStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    REJECTED = "rejected"


class ArtifactKind(StrEnum):
    REVISION_DOCX = "revision_docx"
    REPORT_PDF = "report_pdf"
    PACKAGE_ZIP = "package_zip"


class ReferenceStatus(StrEnum):
    VERIFIED = "verified"
    REVIEW = "review"
    PROBLEM = "problem"


class VerifiedVia(StrEnum):
    CROSSREF = "crossref"
    OPENALEX = "openalex"
    DOAJ = "doaj"


class MonitoringAlertKind(StrEnum):
    RETRACTION = "retraction"
    METADATA_CHANGED = "metadata_changed"
    SOURCE_UNAVAILABLE = "source_unavailable"


ACTIVE_RUN_STATUSES = (
    RunStatus.QUEUED,
    RunStatus.RUNNING,
    RunStatus.AWAITING_APPROVAL,
)
TERMINAL_RUN_STATUSES = (
    RunStatus.COMPLETED,
    RunStatus.REJECTED,
    RunStatus.FAILED,
    RunStatus.CANCELLED,
)


def _enum(enum_type: type[StrEnum], name: str) -> sa.Enum:
    return sa.Enum(
        enum_type,
        name=name,
        native_enum=False,
        create_constraint=True,
        values_callable=lambda items: [item.value for item in items],
        validate_strings=True,
    )


def _json() -> sa.types.TypeEngine[Any]:
    return sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(sa.String(320), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(sa.String(120), nullable=False)
    role: Mapped[Role] = mapped_column(_enum(Role, "role"), nullable=False)
    institution: Mapped[str | None] = mapped_column(sa.String(160), nullable=True)
    is_demo: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, default=False, server_default=sa.false()
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class PasswordResetToken(Base):
    """Token pemulihan kata sandi sekali pakai (internal, kontrak §5.2)."""

    __tablename__ = "password_reset_tokens"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Hanya hash SHA-256 yang disimpan; token asli tidak pernah masuk basis data.
    token_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        sa.UniqueConstraint("token_hash", name="uq_password_reset_tokens_token_hash"),
        sa.Index("ix_password_reset_tokens_user", "user_id"),
    )


class ShareLink(Base):
    """Tautan baca-saja tanpa login untuk satu proyek (kontrak §5.12, §10).

    Token asli hanya dikembalikan sekali saat pembuatan; basis data menyimpan
    hash SHA-256 agar tautan tidak bisa dipulihkan dari baris tabel.
    """

    __tablename__ = "share_links"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        sa.UniqueConstraint("token_hash", name="uq_share_links_token_hash"),
        sa.Index("ix_share_links_project", "project_id"),
    )


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    scheme_code: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    scheme_name: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    institution: Mapped[str] = mapped_column(sa.String(160), nullable=False)
    proposal_type: Mapped[ProposalType] = mapped_column(
        _enum(ProposalType, "proposal_type"),
        nullable=False,
        default=ProposalType.PENELITIAN,
        server_default=ProposalType.PENELITIAN.value,
    )
    deadline_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    citation_style: Mapped[CitationStyle] = mapped_column(
        _enum(CitationStyle, "citation_style"),
        nullable=False,
        default=CitationStyle.AUTO,
        server_default=CitationStyle.AUTO.value,
    )
    status: Mapped[ProjectStatus] = mapped_column(
        _enum(ProjectStatus, "project_status"),
        nullable=False,
        default=ProjectStatus.DRAFT,
    )
    goal: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    data_consent_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), nullable=True
    )
    retention_expires_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        sa.Index("ix_projects_owner_id", "owner_id"),
        sa.Index("ix_projects_status", "status"),
    )


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    kind: Mapped[DocumentKind] = mapped_column(_enum(DocumentKind, "document_kind"), nullable=False)
    version_label: Mapped[str | None] = mapped_column(sa.String(20), nullable=True)
    original_filename: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(sa.String(120), nullable=False)
    size_bytes: Mapped[int] = mapped_column(sa.BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    storage_key: Mapped[str] = mapped_column(sa.String(512), nullable=False)
    page_count: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    parsed_json: Mapped[dict[str, Any] | None] = mapped_column(_json(), nullable=True)
    note: Mapped[str | None] = mapped_column(sa.String(1000), nullable=True)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        sa.UniqueConstraint(
            "project_id",
            "kind",
            "version_label",
            name="uq_documents_project_kind_version",
        ),
        sa.Index("ix_documents_project_kind", "project_id", "kind"),
        sa.Index("ix_documents_project_created", "project_id", "created_at"),
    )


class Ruleset(Base):
    __tablename__ = "rulesets"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    scheme_code: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    institution: Mapped[str] = mapped_column(sa.String(160), nullable=False)
    proposal_type: Mapped[ProposalType] = mapped_column(
        _enum(ProposalType, "proposal_type"),
        nullable=False,
        default=ProposalType.PENELITIAN,
        server_default=ProposalType.PENELITIAN.value,
    )
    year: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    version: Mapped[int] = mapped_column(sa.Integer, nullable=False, default=1)
    name: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    deadline_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    source_document_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[RulesetStatus] = mapped_column(
        _enum(RulesetStatus, "ruleset_status"),
        nullable=False,
        default=RulesetStatus.DRAFT,
    )
    extraction_strategy: Mapped[ExtractionStrategy] = mapped_column(
        _enum(ExtractionStrategy, "extraction_strategy"), nullable=False
    )
    # Peringatan ekstraksi disimpan agar panggilan cache tidak melupakannya.
    warnings: Mapped[list[str]] = mapped_column(_json(), nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        sa.UniqueConstraint(
            "scheme_code",
            "institution",
            "proposal_type",
            "year",
            "version",
            name="uq_rulesets_key_version",
        ),
        sa.Index(
            "ix_rulesets_key_status",
            "scheme_code",
            "institution",
            "proposal_type",
            "year",
            "status",
        ),
        # Hanya satu versi aktif per kombinasi; versi lama harus diarsipkan.
        sa.Index(
            "uq_rulesets_active_key",
            "scheme_code",
            "institution",
            "proposal_type",
            "year",
            unique=True,
            postgresql_where=sa.text("status = 'active'"),
            sqlite_where=sa.text("status = 'active'"),
        ),
    )


class Rule(Base):
    __tablename__ = "rules"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ruleset_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("rulesets.id", ondelete="CASCADE"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    title: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    category: Mapped[str] = mapped_column(sa.String(40), nullable=False)
    requirement: Mapped[str] = mapped_column(sa.Text, nullable=False)
    check_method: Mapped[CheckMethod] = mapped_column(
        _enum(CheckMethod, "check_method"), nullable=False
    )
    severity: Mapped[Severity] = mapped_column(_enum(Severity, "severity"), nullable=False)
    guide_page: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    params: Mapped[dict[str, Any]] = mapped_column(_json(), nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, default=True, server_default=sa.true()
    )

    __table_args__ = (sa.UniqueConstraint("ruleset_id", "code", name="uq_rules_ruleset_code"),)


class Run(Base):
    __tablename__ = "runs"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    ruleset_id: Mapped[uuid.UUID | None] = mapped_column(sa.Uuid(as_uuid=True), nullable=True)
    base_document_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid(as_uuid=True), sa.ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    goal: Mapped[str] = mapped_column(sa.Text, nullable=False)
    status: Mapped[RunStatus] = mapped_column(
        _enum(RunStatus, "run_status"),
        nullable=False,
        default=RunStatus.QUEUED,
    )
    plan: Mapped[list[dict[str, Any]] | None] = mapped_column(_json(), nullable=True)
    penggugur_open: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, default=0, server_default="0"
    )
    catatan_open: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, default=0, server_default="0"
    )
    readiness_score: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    error_code: Mapped[str | None] = mapped_column(sa.String(40), nullable=True)
    error_message: Mapped[str | None] = mapped_column(sa.String(300), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
    )
    started_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        sa.Index("ix_runs_project_created", "project_id", "created_at"),
        sa.Index("ix_runs_status", "status"),
        sa.Index(
            "uq_runs_active_project",
            "project_id",
            unique=True,
            postgresql_where=sa.text("status IN ('queued','running','awaiting_approval')"),
            sqlite_where=sa.text("status IN ('queued','running','awaiting_approval')"),
        ),
    )


class RunEvent(Base):
    __tablename__ = "run_events"

    id: Mapped[int] = mapped_column(
        sa.BigInteger().with_variant(sa.Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    seq: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    type: Mapped[RunEventType] = mapped_column(
        _enum(RunEventType, "run_event_type"), nullable=False
    )
    tool_name: Mapped[str | None] = mapped_column(sa.String(40), nullable=True)
    message: Mapped[str | None] = mapped_column(sa.String(300), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(_json(), nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        sa.UniqueConstraint("run_id", "seq", name="uq_run_events_run_seq"),
        sa.Index("ix_run_events_run_seq", "run_id", "seq"),
    )


class Reference(Base):
    __tablename__ = "references"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=True,
    )
    raw_text: Mapped[str] = mapped_column(sa.Text, nullable=False)
    # Hash teks ternormalisasi menjadi kunci dedupe saat referensi tanpa DOI.
    raw_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    doi: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)
    title: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    authors: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    year: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    journal: Mapped[str | None] = mapped_column(sa.String(300), nullable=True)
    status: Mapped[ReferenceStatus] = mapped_column(
        _enum(ReferenceStatus, "reference_status"),
        nullable=False,
        default=ReferenceStatus.REVIEW,
    )
    verified_via: Mapped[VerifiedVia | None] = mapped_column(
        _enum(VerifiedVia, "verified_via"), nullable=True
    )
    metadata_match: Mapped[dict[str, Any] | None] = mapped_column(_json(), nullable=True)
    retraction_note: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    # Usulan pengganti aditif; tidak pernah mengubah identitas referensi asal.
    replacement: Mapped[dict[str, Any] | None] = mapped_column(_json(), nullable=True)
    checked_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        sa.UniqueConstraint("project_id", "raw_hash", name="uq_references_project_raw_hash"),
        sa.Index(
            "uq_references_project_doi",
            "project_id",
            "doi",
            unique=True,
            postgresql_where=sa.text("doi IS NOT NULL"),
            sqlite_where=sa.text("doi IS NOT NULL"),
        ),
        sa.Index("ix_references_project_status", "project_id", "status"),
        sa.Index("ix_references_doi", "doi"),
    )


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    rule_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid(as_uuid=True), sa.ForeignKey("rules.id"), nullable=True
    )
    code: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    title: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, nullable=False)
    severity: Mapped[Severity] = mapped_column(_enum(Severity, "severity"), nullable=False)
    confidence: Mapped[Confidence] = mapped_column(_enum(Confidence, "confidence"), nullable=False)
    evidence: Mapped[dict[str, Any]] = mapped_column(_json(), nullable=False)
    status: Mapped[FindingStatus] = mapped_column(
        _enum(FindingStatus, "finding_status"),
        nullable=False,
        default=FindingStatus.OPEN,
    )
    proposal: Mapped[dict[str, Any] | None] = mapped_column(_json(), nullable=True)
    ai_note: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        sa.Index("ix_findings_run_severity_status", "run_id", "severity", "status"),
        sa.Index("ix_findings_run_code", "run_id", "code"),
    )


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    gate: Mapped[int] = mapped_column(sa.SmallInteger, nullable=False)
    actor_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
    )
    actor_role: Mapped[Role] = mapped_column(_enum(Role, "role"), nullable=False)
    target_type: Mapped[ApprovalTarget] = mapped_column(
        _enum(ApprovalTarget, "approval_target"), nullable=False
    )
    target_id: Mapped[uuid.UUID | None] = mapped_column(sa.Uuid(as_uuid=True), nullable=True)
    decision: Mapped[ApprovalDecision] = mapped_column(
        _enum(ApprovalDecision, "approval_decision"), nullable=False
    )
    note: Mapped[str | None] = mapped_column(sa.String(1000), nullable=True)
    edited_payload: Mapped[dict[str, Any] | None] = mapped_column(_json(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        sa.Index("ix_approvals_run_gate", "run_id", "gate"),
        # Satu keputusan Persetujuan Final per temuan.
        sa.Index(
            "uq_approvals_gate_target",
            "run_id",
            "gate",
            "target_type",
            "target_id",
            unique=True,
            postgresql_where=sa.text("target_id IS NOT NULL"),
            sqlite_where=sa.text("target_id IS NOT NULL"),
        ),
    )


class Revision(Base):
    __tablename__ = "revisions"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    base_document_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    output_document_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[RevisionStatus] = mapped_column(
        _enum(RevisionStatus, "revision_status"),
        nullable=False,
        default=RevisionStatus.DRAFT,
    )
    diff: Mapped[list[dict[str, Any]]] = mapped_column(_json(), nullable=False, default=list)
    skipped_count: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, default=0, server_default="0"
    )
    warnings_count: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, default=0, server_default="0"
    )
    approved_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(
        sa.BigInteger().with_variant(sa.Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(sa.String(60), nullable=False)
    target_type: Mapped[str | None] = mapped_column(sa.String(30), nullable=True)
    target_id: Mapped[uuid.UUID | None] = mapped_column(sa.Uuid(as_uuid=True), nullable=True)
    # ``metadata`` bentrok dengan atribut deklaratif SQLAlchemy; kolom tetap bernama metadata.
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", _json(), nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (sa.Index("ix_audit_log_project_created", "project_id", "created_at"),)


class Artifact(Base):
    __tablename__ = "artifacts"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    kind: Mapped[ArtifactKind] = mapped_column(_enum(ArtifactKind, "artifact_kind"), nullable=False)
    storage_key: Mapped[str] = mapped_column(sa.String(512), nullable=False)
    sha256: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(sa.BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )


class IdempotencyKey(Base):
    """Kunci idempotensi endpoint permanen (kontrak §1.6).

    Tabel internal; tidak disebut sebagai entitas produk di kontrak. Menyimpan
    hash isi permintaan supaya kunci sama dengan isi berbeda ditolak.
    """

    __tablename__ = "idempotency_keys"

    key: Mapped[str] = mapped_column(sa.String(128), primary_key=True)
    scope: Mapped[str] = mapped_column(sa.String(40), nullable=False)
    request_hash: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    response_status: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    response_body: Mapped[dict[str, Any]] = mapped_column(_json(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )


class VerificationAttempt(Base):
    __tablename__ = "verification_attempts"

    id: Mapped[int] = mapped_column(
        sa.BigInteger().with_variant(sa.Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    reference_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("references.id", ondelete="CASCADE"),
        nullable=False,
    )
    source: Mapped[VerifiedVia] = mapped_column(_enum(VerifiedVia, "verified_via"), nullable=False)
    query: Mapped[str] = mapped_column(sa.Text, nullable=False)
    found: Mapped[bool] = mapped_column(sa.Boolean, nullable=False)
    http_status: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    response_excerpt: Mapped[dict[str, Any] | None] = mapped_column(_json(), nullable=True)
    error_code: Mapped[str | None] = mapped_column(sa.String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (sa.Index("ix_verification_attempts_reference", "reference_id", "created_at"),)


class MonitoringJob(Base):
    """Jadwal pemantauan pascapengajuan per referensi (kontrak §4.3)."""

    __tablename__ = "monitoring_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    reference_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("references.id", ondelete="CASCADE"),
        nullable=False,
    )
    next_run_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    last_run_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    last_status: Mapped[ReferenceStatus | None] = mapped_column(
        _enum(ReferenceStatus, "reference_status"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, default=True, server_default=sa.true()
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        sa.UniqueConstraint(
            "project_id",
            "reference_id",
            name="uq_monitoring_jobs_project_reference",
        ),
        sa.Index(
            "ix_monitoring_jobs_due",
            "next_run_at",
            postgresql_where=sa.text("is_active = true"),
            sqlite_where=sa.text("is_active = true"),
        ),
    )


class MonitoringAlert(Base):
    """Peringatan pemantauan: penarikan, metadata berubah, sumber gagal."""

    __tablename__ = "monitoring_alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    reference_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(as_uuid=True),
        sa.ForeignKey("references.id", ondelete="CASCADE"),
        nullable=False,
    )
    kind: Mapped[MonitoringAlertKind] = mapped_column(
        _enum(MonitoringAlertKind, "monitoring_alert_kind"), nullable=False
    )
    message: Mapped[str] = mapped_column(sa.String(500), nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        sa.Index(
            "ix_monitoring_alerts_project_ack",
            "project_id",
            "acknowledged_at",
        ),
    )
