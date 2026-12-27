import type {
  AuditLogItem,
  Confidence,
  DraftLocator,
  FinalApprovalDecisionRequest,
  RevisionActionPayload,
  RunStatus,
  Severity,
  SubmissionPackage,
} from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";

import { formatRevisionActionAfter, revisionActionLabel } from "./revision";
import { normalizeNote, NOTE_MAX_CHARS } from "./validation";

export type ApprovalDecisionKind = "accept" | "edit" | "reject";
export type ApprovalScenario = "menunggu" | "terkirim";
export type ApprovalDraftFormat = "docx" | "pdf" | null;

export interface ApprovalEvidenceView {
  guidePage: number | null;
  draftPage: number | null;
  draftLocator: DraftLocator | null;
  excerpt: string | null;
}

export interface ApprovalFindingView {
  id: string;
  title: string;
  severity: Severity;
  suggestedAction: string;
  metadata: string;
  confidence: Confidence | null;
  evidence: ApprovalEvidenceView | null;
  oldLabel: string;
  oldText: string;
  newLabel: string;
  newText: string;
  editableProposal: RevisionActionPayload | null;
}

export interface ApprovalDecisionState {
  decision: ApprovalDecisionKind;
  note: string;
  editedAction: RevisionActionPayload | null;
}

export interface EndorsementState {
  uploaded: boolean;
  filename: string | null;
  sizeBytes: number | null;
  note: string | null;
  versionLabel: string | null;
  createdAt: string | null;
}

export interface ReferenceSummaryView {
  available: boolean;
  total: number;
  verified: number;
  review: number;
}

export interface ApprovalData {
  projectId: string;
  schemeName: string;
  title: string;
  draftVersion: string;
  nextVersion: string;
  draftFormat: ApprovalDraftFormat;
  researcherName: string;
  runStatus: RunStatus;
  pendingApproval: boolean;
  findings: ApprovalFindingView[];
  decisions: Record<string, ApprovalDecisionState>;
  endorsement: EndorsementState;
  finalPackage: SubmissionPackage | null;
  referenceSummary: ReferenceSummaryView;
  outputFiles: string[];
  contextNotice: string | null;
  decidedAtLabel: string | null;
  automaticDecision: boolean;
}

export interface ApprovalNotice {
  message: string;
  tone: StatusTone;
}

export type ApprovalActionResult =
  | { ok: true }
  | { ok: false; error: string };

export interface ApproachDecisionBadge {
  label: string;
  tone: StatusTone;
}

export interface ApprovalListSummary {
  approved: number;
  rejected: number;
  text: string;
}

export interface ApprovalReadinessSummary {
  requiredDone: number;
  requiredTotal: number;
  complete: boolean;
  referenceHeading: string;
  referenceText: string;
  outputFiles: string[];
}

export function emptyEndorsement(): EndorsementState {
  return {
    createdAt: null,
    filename: null,
    note: null,
    sizeBytes: null,
    uploaded: false,
    versionLabel: null,
  };
}

export function initialDecision(): ApprovalDecisionState {
  return { decision: "accept", editedAction: null, note: "" };
}

export function initialDecisions(
  findings: ApprovalFindingView[],
): Record<string, ApprovalDecisionState> {
  return Object.fromEntries(
    findings.map((finding) => [finding.id, initialDecision()]),
  );
}

export function toggleDecisionAccepted(
  state: ApprovalDecisionState,
): ApprovalDecisionState {
  if (state.decision === "reject") {
    return { ...state, decision: "accept", editedAction: null };
  }
  return { ...state, decision: "reject", editedAction: null };
}

export function decisionForEdit(
  state: ApprovalDecisionState,
  action: RevisionActionPayload,
): ApprovalDecisionState {
  return { ...state, decision: "edit", editedAction: action };
}

export function decisionWithNote(
  state: ApprovalDecisionState,
  note: string,
): ApprovalDecisionState {
  return { ...state, note: note.trim() };
}

export function decisionBadge(
  state: ApprovalDecisionState,
): ApproachDecisionBadge {
  if (state.decision === "reject") {
    return { label: "Ditolak", tone: "error" };
  }
  if (state.decision === "edit") {
    return { label: "Diedit", tone: "primary" };
  }
  return { label: "Disetujui", tone: "success" };
}

const SEVERITY_LABELS: Record<Severity, string> = {
  penggugur: "Wajib diperbaiki",
  catatan: "Saran perbaikan",
};

const SEVERITY_TONES: Record<Severity, "error" | "warning"> = {
  penggugur: "error",
  catatan: "warning",
};

export function severityLabel(severity: Severity): string {
  return SEVERITY_LABELS[severity];
}

export function severityTone(severity: Severity): "error" | "warning" {
  return SEVERITY_TONES[severity];
}

export function editSummaryText(action: RevisionActionPayload): string {
  return `${revisionActionLabel(action)} → ${formatRevisionActionAfter(action)}`;
}

export type FinalApprovalBuildResult =
  | { ok: true; decisions: FinalApprovalDecisionRequest[] }
  | { ok: false; error: string };

/**
 * Menyusun payload Persetujuan Final. Daftar temuan kosong tetap sah dan
 * mengirim `decisions: []` supaya backend mencatat audit lalu melanjutkan agen.
 */
export function buildFinalApprovalDecisions(
  findings: ApprovalFindingView[],
  decisions: Record<string, ApprovalDecisionState>,
): FinalApprovalBuildResult {
  const payload: FinalApprovalDecisionRequest[] = [];
  for (const finding of findings) {
    const state = decisions[finding.id];
    if (!state) {
      return {
        error: `Temuan "${finding.title}" belum diputuskan.`,
        ok: false,
      };
    }
    if (state.note.length > NOTE_MAX_CHARS) {
      return {
        error: `Catatan temuan "${finding.title}" melebihi ${NOTE_MAX_CHARS} karakter.`,
        ok: false,
      };
    }
    const note = normalizeNote(state.note);
    if (state.decision === "edit") {
      if (!state.editedAction) {
        return {
          error: `Suntingan untuk temuan "${finding.title}" belum lengkap.`,
          ok: false,
        };
      }
      payload.push({
        decision: "edit",
        edited_payload: state.editedAction,
        finding_id: finding.id,
        note,
      });
      continue;
    }
    payload.push({
      decision: state.decision,
      finding_id: finding.id,
      note,
    });
  }
  return { decisions: payload, ok: true };
}

export function canSubmitFinalApproval(
  data: ApprovalData,
  confirmed: boolean,
): boolean {
  if (!data.pendingApproval || !confirmed) {
    return false;
  }
  return buildFinalApprovalDecisions(data.findings, data.decisions).ok;
}

/** Tombol Setuju memakai dialog konfirmasi sebagai pengganti centang. */
export function canSubmitConfirmedFinalApproval(data: ApprovalData): boolean {
  if (!data.pendingApproval) {
    return false;
  }
  return buildFinalApprovalDecisions(data.findings, data.decisions).ok;
}

export function listSummary(data: ApprovalData): ApprovalListSummary {
  let approved = 0;
  let rejected = 0;
  for (const finding of data.findings) {
    const state = data.decisions[finding.id];
    if (!state) {
      continue;
    }
    if (state.decision === "reject") {
      rejected += 1;
    } else {
      approved += 1;
    }
  }
  const rejectedText = rejected > 0 ? ` · ${rejected} ditolak` : "";
  return {
    approved,
    rejected,
    text: `${approved} disetujui${rejectedText}`,
  };
}

export function buildReadiness(data: ApprovalData): ApprovalReadinessSummary {
  const decidedFindings = data.findings.filter(
    (finding) => data.decisions[finding.id] !== undefined,
  ).length;
  const requiredTotal = data.findings.length;
  const summary = data.referenceSummary;
  return {
    complete: requiredTotal === 0 || decidedFindings >= requiredTotal,
    outputFiles: data.outputFiles,
    referenceHeading: summary.available
      ? `Status ${summary.total} daftar pustaka`
      : "Status daftar pustaka",
    referenceText: summary.available
      ? `${summary.verified} aman · ${summary.review} ditinjau`
      : "Belum tersedia di layar ini.",
    requiredDone: decidedFindings,
    requiredTotal,
  };
}

export function approvalSubtitle(data: ApprovalData): string {
  const base = data.title;
  if (data.pendingApproval) {
    return `${base} — tinjau perbandingan berkas lama dan baru, lalu simpan Persetujuan Final sebelum berkas ${data.nextVersion} dibuat.`;
  }
  if (data.runStatus === "completed") {
    return data.automaticDecision
      ? `${base} — Persetujuan Final diputuskan otomatis oleh sistem dan berkas ${data.nextVersion} sudah dibuat.`
      : `${base} — Persetujuan Final tersimpan dan berkas ${data.nextVersion} sudah dibuat.`;
  }
  if (data.runStatus === "failed") {
    return `${base} — Persetujuan Final tersimpan, tetapi agen gagal melanjutkan. Periksa Riwayat.`;
  }
  if (data.runStatus === "cancelled") {
    return `${base} — Pemeriksaan dibatalkan; keputusan tidak dilanjutkan.`;
  }
  return `${base} — Persetujuan Final untuk berkas ${data.nextVersion} sudah tercatat.`;
}

/** Keputusan per temuan hanya dapat diubah selama Persetujuan Final masih menunggu. */
export function isDecisionsEditable(data: ApprovalData): boolean {
  return data.pendingApproval;
}

/** Halaman pengesahan opsional dan tidak pernah menjadi syarat pengiriman. */
export function canUploadEndorsement(data: ApprovalData): boolean {
  return data.pendingApproval;
}

/** Deteksi keputusan otomatis dari audit run, termasuk jalur tanpa temuan. */
export function automaticDecisionFromAudit(
  audit: AuditLogItem[],
  runId: string,
): boolean {
  return audit.some((item) => {
    if (item.target_id !== runId) {
      return false;
    }
    if (item.action === "final_approval_skipped_no_findings") {
      return true;
    }
    return (
      item.action === "final_approval.decided" && item.metadata.auto === true
    );
  });
}

export function isLegacyAwaitingApproval(data: ApprovalData): boolean {
  return data.pendingApproval && data.runStatus === "awaiting_approval";
}

export function canApproveAllLegacy(data: ApprovalData): boolean {
  return isLegacyAwaitingApproval(data) && data.findings.length > 0;
}

export function bulkAcceptDecisions(
  findings: ApprovalFindingView[],
): FinalApprovalDecisionRequest[] {
  return findings.map((finding) => ({
    decision: "accept",
    finding_id: finding.id,
    note: null,
  }));
}

export function finalApprovalResponseNotice(response: {
  status: RunStatus;
  replayed?: boolean;
}): ApprovalNotice {
  if (response.replayed) {
    return {
      message: "Keputusan sudah tersimpan sebelumnya.",
      tone: "neutral",
    };
  }
  if (response.status === "awaiting_approval") {
    return {
      message:
        "Keputusan tersimpan, tetapi agen belum berhasil dilanjutkan. Periksa Riwayat lalu coba lagi.",
      tone: "error",
    };
  }
  return {
    message: finalApprovalSuccessMessage(response.status),
    tone: response.status === "failed" ? "error" : "success",
  };
}

export function finalApprovalSuccessMessage(status: RunStatus): string {
  if (status === "completed") {
    return "Persetujuan Final tersimpan dan paket final sudah dibuat.";
  }
  if (status === "failed") {
    return "Persetujuan Final tersimpan, tetapi agen gagal melanjutkan. Periksa Riwayat.";
  }
  if (status === "running") {
    return "Persetujuan Final tersimpan; agen melanjutkan pembuatan revisi dan paket.";
  }
  return "Persetujuan Final tersimpan dan tercatat.";
}
