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
  type ApprovalData,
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

function contextNoticeFor(approvals: RunApprovals): string | null {
  if (!approvals.pending_approval || approvals.findings.length > 0) {
    return null;
  }
  return "Tidak ada temuan terbuka. Simpan Persetujuan Final tanpa keputusan agar agen dapat melanjutkan.";
}

/** Menyusun model layar Persetujuan Final dari respons API nyata tanpa mengarang data. */
export function buildLiveApprovalData(input: LiveApprovalInput): ApprovalData {
  const { project, run, approvals, user, referenceSummary } = input;
  const draft = latestDocument(project, "draft");
  const draftVersion = normalizeDraftVersion(draft?.version_label);
  const nextVersion = nextVersionOf(draftVersion);
  const findings = liveFindings(approvals, draftVersion, nextVersion);
  const finished =
    run.status === "completed" ||
    run.status === "failed" ||
    run.status === "rejected" ||
    run.status === "cancelled";
  return {
    contextNotice: contextNoticeFor(approvals),
    daysRemaining: project.days_remaining_wib,
    decidedAtLabel:
      finished && run.finished_at
        ? formatWibDateTime(run.finished_at)
        : null,
    decisions: initialDecisions(findings),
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
