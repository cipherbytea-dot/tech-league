"""State types untuk graf LangGraph Telisik."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class Evidence:
    """Bukti temuan: halaman panduan dan lokasi di draf."""

    guide_page: int | None
    draft_page: int | None
    draft_locator: dict[str, int] | None = None
    excerpt: str = ""


@dataclass(frozen=True)
class Proposal:
    """Usulan perbaikan untuk satu temuan."""

    action: str
    params: dict[str, Any]


@dataclass(frozen=True)
class FindingDraft:
    """Temuan dalam state agen (belum diputuskan Persetujuan Final)."""

    code: str
    title: str
    description: str
    severity: str  # "penggugur" | "catatan"
    confidence: str  # "pasti" | "perkiraan" | "model"
    evidence: Evidence
    proposal: Proposal | None = None


@dataclass(frozen=True)
class Reference:
    """Entri pustaka dalam state agen."""

    raw_text: str
    doi: str | None = None
    title: str | None = None
    authors: str | None = None
    year: int | None = None
    journal: str | None = None
    status: str | None = None  # "verified" | "review" | "problem"
    verified_via: str | None = None
    metadata_match: dict[str, Any] | None = None
    retraction_note: str | None = None


@dataclass(frozen=True)
class PlanStep:
    """Satu langkah rencana kerja yang ditampilkan di UI."""

    step: int
    action: str
    label: str
    status: str  # "pending" | "running" | "done" | "skipped"
    reason: str = ""
    estimated_ms: int | None = None
    skip_reason: str | None = None


@dataclass(frozen=True)
class Approval:
    """Keputusan manusia pada Persetujuan Final."""

    gate: int  # selalu 1
    finding_id: str
    decision: str  # "accept" | "edit" | "reject"
    actor_id: UUID
    edited_proposal: Proposal | None = None


@dataclass(frozen=True)
class Artifact:
    """Berkas keluaran agen."""

    kind: str
    document_id: UUID
    version_label: str
    filename: str


@dataclass(frozen=True)
class AuditEntry:
    """Jejak audit langkah agen."""

    step: str
    actor: str  # "agent" | "user"
    detail: str
    timestamp: str


@dataclass
class AgentState:
    """State minimal graf LangGraph (wajib AGENTS.md §3)."""

    project_id: UUID
    goal: str
    ruleset_id: UUID | None = None
    proposal_type: str = "penelitian"
    draft_format: str = "docx"
    rules: list[Any] = field(default_factory=list)
    measurements: dict[str, Any] = field(default_factory=dict)
    findings: list[FindingDraft] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)
    plan: list[PlanStep] = field(default_factory=list)
    proposals: list[Proposal] = field(default_factory=list)
    approvals: list[Approval] = field(default_factory=list)
    artifacts: list[Artifact] = field(default_factory=list)
    audit: list[AuditEntry] = field(default_factory=list)

    # Medan operasional
    run_id: UUID | None = None
    document_ids: dict[str, UUID] = field(default_factory=dict)
    status: str = "running"
    error: str | None = None
    monitor_refs: bool = False
