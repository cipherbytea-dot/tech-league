import type {
  AuthUser,
  DocumentSummary,
  Finding,
  FindingStatus,
  ProjectDetail,
  ReferenceCounts,
  Run,
  RunApprovals,
} from "@/lib/api/types";

import { approvalEvidenceView } from "./evidence";
import {
  formatWibDateTime,
  nextVersionOf,
  normalizeDraftVersion,
} from "./format";
import {
  emptyEndorsement,
  initialDecisions,
  type ApprovalData,
  type ApprovalDecisionState,
  type ApprovalDraftFormat,
  type ApprovalFindingView,
  type EndorsementState,
} from "./model";
import { inferRevisionAction, previewElementLabel } from "./revision";

export interface LiveApprovalInput {
  project: ProjectDetail;
  run: Run;
  approvals: RunApprovals;
  user: AuthUser;
  referenceSummary: ReferenceCounts | null;
  findingDetails?: Finding[] | null;
  runFindings?: Finding[] | null;
  automaticDecision?: boolean;
}

const FINDING_STATUS_LABELS: Record<FindingStatus, string> = {
  accepted: "Disetujui",
  edited: "Diedit",
  fixed: "Diperbaiki",
  open: "Terbuka",
  rejected: "Ditolak",
};

function decidedFindingView(
  finding: Finding,
  draftVersion: string,
  nextVersion: string,
): ApprovalFindingView {
  const excerpt = finding.evidence.excerpt?.trim();
  const status = FINDING_STATUS_LABELS[finding.status];
  return {
    confidence: finding.confidence,
    editableProposal: null,
    evidence: approvalEvidenceView(finding.evidence),
    id: finding.id,
    metadata: `Panduan hal. ${finding.evidence.guide_page ?? "—"} · Draf hal. ${finding.evidence.draft_page ?? "—"} · ${status}`,
    newLabel: `Keputusan (${nextVersion})`,
    newText: `${status} pada pemeriksaan ini.`,
    oldLabel: `Draf (${draftVersion})`,
    oldText: excerpt || finding.description,
    severity: finding.severity,
    suggestedAction: finding.description,
    title: finding.title,
  };
}

function decisionForStatus(
  finding: Finding,
): ApprovalDecisionState | undefined {
  const base = { editedAction: null, note: "" };
  if (finding.status === "rejected") {
    return { ...base, decision: "reject" };
  }
  if (finding.status === "edited") {
    return { ...base, decision: "edit" };
  }
  if (finding.status === "accepted" || finding.status === "fixed") {
    return { ...base, decision: "accept" };
  }
  return undefined;
}

function decidedFindings(
  findings: Finding[],
  draftVersion: string,
  nextVersion: string,
): {
  findings: ApprovalFindingView[];
  decisions: Record<string, ApprovalDecisionState>;
} {
  const views = findings.map((finding) =>
    decidedFindingView(finding, draftVersion, nextVersion),
  );
  const decisions: Record<string, ApprovalDecisionState> = {};
  for (const finding of findings) {
    const state = decisionForStatus(finding);
    if (state) {
      decisions[finding.id] = state;
    }
  }
  return { findings: views, decisions };
}

function latestDocument(
  project: ProjectDetail,
  kind: DocumentSummary["kind"],
): DocumentSummary | null {
  const documents = project.documents
    .filter((document) => document.kind === kind)
    .slice()
    .sort((left, right) => right.created_at.localeCompare(left.created_at));
  return documents[0] ?? null;
}

function draftFormatOf(document: DocumentSummary | null): ApprovalDraftFormat {
  if (!document) {
    return null;
  }
  return document.original_filename.toLowerCase().endsWith(".pdf")
    ? "pdf"
    : "docx";
}

function endorsementFromProject(project: ProjectDetail): EndorsementState {
  const document = latestDocument(project, "endorsement");
  if (!document) {
    return emptyEndorsement();
  }
  return {
    createdAt: document.created_at,
    filename: document.original_filename,
    note: document.note,
    sizeBytes: document.size_bytes,
    uploaded: true,
    versionLabel: document.version_label,
  };
}

export function liveFindings(
  approvals: RunApprovals,
  draftVersion: string,
  nextVersion: string,
  findingDetails: Finding[] | null = null,
): ApprovalFindingView[] {
  const previews = new Map(
    approvals.revisions_preview.map((preview) => [
      preview.finding_id,
      preview,
    ]),
  );
  const detailsById = new Map(
    (findingDetails ?? []).map((finding) => [finding.id, finding]),
  );
  return approvals.findings.map((finding) => {
    const preview = previews.get(finding.finding_id);
    const detail = detailsById.get(finding.finding_id);
    const suggested =
      finding.suggested_action.trim() ||
      "Tinjau manual; tidak ada usulan otomatis.";
    const metadata = preview
      ? `Pratinjau ${previewElementLabel(preview.element)} · ${suggested}`
      : suggested;
    return {
      confidence: detail?.confidence ?? null,
      editableProposal: preview
        ? inferRevisionAction(preview.element, preview.after)
        : null,
      evidence: detail ? approvalEvidenceView(detail.evidence) : null,
      id: finding.finding_id,
      metadata,
      newLabel: `Baru (${nextVersion} · Pratinjau revisi)`,
      newText:
        preview?.after ?? "Belum ada pratinjau perubahan dari server.",
      oldLabel: `Lama (${draftVersion} · Draf)`,
      oldText:
        preview?.before ?? "Nilai lama belum tersedia dari server.",
      severity: finding.severity,
      suggestedAction: suggested,
      title: finding.title,
    };
  });
}

function contextNoticeFor(approvals: RunApprovals): string | null {
  if (!approvals.pending_approval || approvals.findings.length > 0) {
    return null;
  }
  return "Tidak ada temuan terbuka. Simpan Persetujuan Final tanpa keputusan agar agen dapat melanjutkan.";
}

/** Menyusun model layar Persetujuan Final dari respons API nyata tanpa mengarang data. */
export function buildLiveApprovalData(input: LiveApprovalInput): ApprovalData {
  const {
    project,
    run,
    approvals,
    user,
    referenceSummary,
    findingDetails,
    runFindings,
  } = input;
  const draft = latestDocument(project, "draft");
  const draftVersion = normalizeDraftVersion(draft?.version_label);
  const nextVersion = nextVersionOf(draftVersion);
  const decided =
    runFindings != null
      ? decidedFindings(runFindings, draftVersion, nextVersion)
      : null;
  const findings = decided
    ? decided.findings
    : liveFindings(approvals, draftVersion, nextVersion, findingDetails);
  const finished =
    run.status === "completed" ||
    run.status === "failed" ||
    run.status === "rejected" ||
    run.status === "cancelled";
  return {
    automaticDecision: input.automaticDecision ?? false,
    contextNotice: contextNoticeFor(approvals),
    decidedAtLabel:
      finished && run.finished_at
        ? formatWibDateTime(run.finished_at)
        : null,
    decisions: decided ? decided.decisions : initialDecisions(findings),
    draftFormat: draftFormatOf(draft),
    draftVersion,
    endorsement: endorsementFromProject(project),
    finalPackage: null,
    findings,
    nextVersion,
    outputFiles: [],
    pendingApproval: approvals.pending_approval,
    projectId: project.id,
    referenceSummary: referenceSummary
      ? {
          available: true,
          review: referenceSummary.review,
          total: referenceSummary.total,
          verified: referenceSummary.verified,
        }
      : { available: false, review: 0, total: 0, verified: 0 },
    researcherName: user.full_name,
    runStatus: run.status,
    schemeName: project.scheme_name,
    title: project.title,
  };
}
