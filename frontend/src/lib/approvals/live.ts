import type {
  AuthUser,
  DocumentSummary,
  ProjectDetail,
  ReferenceCounts,
  Run,
  RunApprovals,
} from "@/lib/api/types";

import {
  formatWibDateTime,
  nextVersionOf,
  normalizeDraftVersion,
} from "./format";
import {
  emptyEndorsement,
  initialDecisions,
  type ApprovalDraftFormat,
  type ApprovalFindingView,
  type ApprovalGateData,
  type ApprovalRole,
  type EndorsementState,
} from "./model";
import { inferRevisionAction, previewElementLabel } from "./revision";

export interface LiveApprovalInput {
  project: ProjectDetail;
  run: Run;
  approvals: RunApprovals;
  user: AuthUser;
  referenceSummary: ReferenceCounts | null;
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
): ApprovalFindingView[] {
  const previews = new Map(
    approvals.revisions_preview.map((preview) => [
      preview.finding_id,
      preview,
    ]),
  );
  return approvals.findings.map((finding) => {
    const preview = previews.get(finding.finding_id);
    const suggested =
      finding.suggested_action.trim() ||
      "Tinjau manual; tidak ada usulan otomatis.";
    const metadata = preview
      ? `Pratinjau ${previewElementLabel(preview.element)} · ${suggested}`
      : suggested;
    return {
      editableProposal: preview
        ? inferRevisionAction(preview.element, preview.after)
        : null,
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

function gate1SubmittedFrom(run: Run, approvals: RunApprovals): boolean {
  if (approvals.pending_gate === 1 || run.status === "awaiting_gate1") {
    return false;
  }
  if (approvals.pending_gate === 2) {
    return true;
  }
  if (
    run.status === "awaiting_gate2" ||
    run.status === "completed" ||
    run.status === "rejected"
  ) {
    return true;
  }
  return Boolean(approvals.gate2?.authorized);
}

function liveRole(user: AuthUser): ApprovalRole {
  return user.role === "peninjau" ? "peninjau" : "pengusul";
}

function contextNoticeFor(approvals: RunApprovals): string | null {
  if (approvals.findings.length > 0) {
    return null;
  }
  if (approvals.pending_gate === 2) {
    return "Daftar perbandingan perubahan tidak lagi dikirim server pada tahap ini; peninjau dapat mengotorisasi setelah halaman pengesahan tersedia.";
  }
  if (approvals.pending_gate === 1) {
    return "Tidak ada temuan terbuka yang menunggu keputusan.";
  }
  return null;
}

/** Menyusun model layar persetujuan dari respons API nyata tanpa mengarang data. */
export function buildLiveApprovalData(
  input: LiveApprovalInput,
): ApprovalGateData {
  const { project, run, approvals, user, referenceSummary } = input;
  const draft = latestDocument(project, "draft");
  const draftVersion = normalizeDraftVersion(draft?.version_label);
  const nextVersion = nextVersionOf(draftVersion);
  const findings = liveFindings(approvals, draftVersion, nextVersion);
  const role = liveRole(user);
  const canAuthorizeReviewer =
    role === "peninjau" && project.reviewer?.id === user.id;
  const roleNotice =
    role === "peninjau" && !canAuthorizeReviewer
      ? project.reviewer
        ? "Hanya peninjau yang ditugaskan yang dapat mengotorisasi pengiriman."
        : "Peninjau belum ditugaskan untuk proyek ini."
      : null;
  const packageFile = approvals.gate2?.package ?? null;
  const gate2Authorized =
    Boolean(approvals.gate2?.authorized) || run.status === "completed";
  const pengusulName =
    user.role === "pengusul" ? user.full_name : "Pengusul";
  return {
    canAuthorizeReviewer,
    contextNotice: contextNoticeFor(approvals),
    daysRemaining: project.days_remaining_wib,
    decisions: initialDecisions(findings),
    draftFormat: draftFormatOf(draft),
    draftVersion,
    endorsement: endorsementFromProject(project),
    finalPackage: packageFile,
    findings,
    gate1Submitted: gate1SubmittedFrom(run, approvals),
    gate1SubmittedLabel: null,
    gate2Authorized,
    gate2AuthorizedLabel: gate2Authorized
      ? formatWibDateTime(run.finished_at)
      : null,
    gate2Rejected: run.status === "rejected",
    nextVersion,
    outputFiles: packageFile ? [packageFile.filename] : [],
    pengusulName,
    peninjauName: project.reviewer?.full_name ?? "Peninjau",
    projectId: project.id,
    referenceSummary: referenceSummary
      ? {
          available: true,
          review: referenceSummary.review,
          total: referenceSummary.total,
          verified: referenceSummary.verified,
        }
      : { available: false, review: 0, total: 0, verified: 0 },
    role,
    roleNotice,
    schemeName: project.scheme_name,
    title: project.title,
  };
}
