import type {
  Gate1DecisionRequest,
  Gate2Package,
  Gate2Request,
  RevisionActionPayload,
  RunStatus,
  Severity,
} from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";

import { shortWibClock } from "./format";
import { formatRevisionActionAfter, revisionActionLabel } from "./revision";
import { normalizeNote, NOTE_MAX_CHARS } from "./validation";

export type ApprovalRole = "pengusul" | "peninjau";
export type ApprovalDecisionKind = "accept" | "edit" | "reject";
export type ApprovalScenario = "pengusul" | "peninjau" | "terkirim" | "ditolak";
export type ApprovalAction = "gate1" | "endorsement" | "gate2";
export type ApprovalDraftFormat = "docx" | "pdf" | null;
export type ApprovalStageState = "pending" | "active" | "done" | "rejected";

export interface ApprovalFindingView {
  id: string;
  title: string;
  severity: Severity;
  suggestedAction: string;
  metadata: string;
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

export interface ApprovalGateData {
  projectId: string;
  schemeName: string;
  title: string;
  draftVersion: string;
  nextVersion: string;
  draftFormat: ApprovalDraftFormat;
  daysRemaining: number;
  role: ApprovalRole;
  pengusulName: string;
  peninjauName: string;
  canAuthorizeReviewer: boolean;
  roleNotice: string | null;
  findings: ApprovalFindingView[];
  decisions: Record<string, ApprovalDecisionState>;
  gate1Submitted: boolean;
  gate1SubmittedLabel: string | null;
  endorsement: EndorsementState;
  gate2Authorized: boolean;
  gate2AuthorizedLabel: string | null;
  gate2Rejected: boolean;
  finalPackage: Gate2Package | null;
  referenceSummary: ReferenceSummaryView;
  outputFiles: string[];
  contextNotice: string | null;
}

export interface ApprovalNotice {
  message: string;
  tone: StatusTone;
}

export type GateActionResult =
  | { ok: true }
  | { ok: false; error: string };

export interface ApproachDecisionBadge {
  label: string;
  tone: StatusTone;
}

export interface StageCardView {
  key: "stage1" | "stage2";
  title: string;
  statusLabel: string;
  description: string;
  state: ApprovalStageState;
}

export interface ApprovalListSummary {
  approved: number;
  rejected: number;
  pendingFiles: number;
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

export interface Gate2SummaryRow {
  label: string;
  value: string;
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

export function editSummaryText(action: RevisionActionPayload): string {
  return `${revisionActionLabel(action)} → ${formatRevisionActionAfter(action)}`;
}

export type Gate1BuildResult =
  | { ok: true; decisions: Gate1DecisionRequest[] }
  | { ok: false; error: string };

/** Menyusun payload Gerbang 1 dan menolak keputusan yang belum lengkap. */
export function buildGate1Decisions(
  findings: ApprovalFindingView[],
  decisions: Record<string, ApprovalDecisionState>,
): Gate1BuildResult {
  if (findings.length === 0) {
    return { error: "Tidak ada temuan yang dapat diputuskan.", ok: false };
  }
  const payload: Gate1DecisionRequest[] = [];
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

export function canSubmitGate1(
  data: ApprovalGateData,
  confirmed: boolean,
): boolean {
  if (data.role !== "pengusul" || data.gate1Submitted || !confirmed) {
    return false;
  }
  return buildGate1Decisions(data.findings, data.decisions).ok;
}

export function listSummary(data: ApprovalGateData): ApprovalListSummary {
  let approvedFindings = 0;
  let rejected = 0;
  for (const finding of data.findings) {
    const state = data.decisions[finding.id];
    if (!state) {
      continue;
    }
    if (state.decision === "reject") {
      rejected += 1;
    } else {
      approvedFindings += 1;
    }
  }
  const approved = approvedFindings + (data.endorsement.uploaded ? 1 : 0);
  const pendingFiles = data.endorsement.uploaded ? 0 : 1;
  const rejectedText = rejected > 0 ? ` · ${rejected} ditolak` : "";
  return {
    approved,
    pendingFiles,
    rejected,
    text: `${approved} disetujui${rejectedText} · ${pendingFiles} butuh berkas`,
  };
}

export function buildReadiness(
  data: ApprovalGateData,
): ApprovalReadinessSummary {
  const decidedFindings = data.findings.filter(
    (finding) => data.decisions[finding.id] !== undefined,
  ).length;
  const requiredTotal = data.findings.length + 1;
  const requiredDone = decidedFindings + (data.endorsement.uploaded ? 1 : 0);
  const summary = data.referenceSummary;
  return {
    complete: requiredTotal > 0 && requiredDone >= requiredTotal,
    outputFiles: data.outputFiles,
    referenceHeading: summary.available
      ? `Status ${summary.total} daftar pustaka`
      : "Status daftar pustaka",
    referenceText: summary.available
      ? `${summary.verified} aman · ${summary.review} ditinjau`
      : "Belum tersedia di layar ini.",
    requiredDone,
    requiredTotal,
  };
}

export function approvalSubtitle(data: ApprovalGateData): string {
  const base = data.title;
  if (data.gate2Authorized) {
    return `${base} — Berkas akhir ${data.nextVersion} telah diotorisasi Peninjau.`;
  }
  if (data.gate2Rejected) {
    return `${base} — Peninjau menolak pengiriman berkas akhir ${data.nextVersion}; berkas tidak dikirim.`;
  }
  if (data.gate1Submitted && !data.endorsement.uploaded) {
    return `${base} — Persetujuan Pengusul tersimpan; lengkapi halaman pengesahan sebelum Peninjau mengesahkan berkas akhir ${data.nextVersion}.`;
  }
  if (data.gate1Submitted) {
    return `${base} — Pengusul telah menyetujui semua perubahan; giliran Peninjau mengesahkan berkas akhir ${data.nextVersion}.`;
  }
  if (data.role === "peninjau") {
    return `${base} — Menunggu persetujuan Pengusul sebelum Peninjau mengesahkan berkas akhir ${data.nextVersion}.`;
  }
  return `${base} — tinjau perbandingan berkas lama dan baru sebelum disahkan oleh Peninjau.`;
}

export function stageCards(data: ApprovalGateData): StageCardView[] {
  const stage1Description = data.gate1Submitted
    ? `Disetujui ${data.pengusulName}${
        data.gate1SubmittedLabel ? ` pada ${data.gate1SubmittedLabel}.` : "."
      }`
    : `${data.pengusulName} memeriksa setiap usulan perbaikan dan perbandingan berkas lama vs baru.`;
  let stage2State: ApprovalStageState = "pending";
  let stage2Label = "Menunggu Pengusul";
  let stage2Description = `${data.peninjauName} mengesahkan pembuatan berkas final ${data.nextVersion} setelah semua butir wajib lengkap.`;
  if (data.gate2Authorized) {
    stage2State = "done";
    stage2Label = "Selesai diotorisasi";
    stage2Description = `Berkas final ${data.nextVersion} telah diotorisasi ${data.peninjauName} dan dicatat di Riwayat.`;
  } else if (data.gate2Rejected) {
    stage2State = "rejected";
    stage2Label = "Ditolak Peninjau";
    stage2Description = `${data.peninjauName} menolak pengiriman berkas final ${data.nextVersion}.`;
  } else if (data.gate1Submitted && data.endorsement.uploaded) {
    stage2State = "active";
    stage2Label = "Sedang ditinjau";
    stage2Description = `${data.peninjauName} memeriksa hasil persetujuan Pengusul untuk mengesahkan berkas final ${data.nextVersion}.`;
  }
  return [
    {
      description: stage1Description,
      key: "stage1",
      state: data.gate1Submitted ? "done" : "active",
      statusLabel: data.gate1Submitted ? "Selesai disetujui" : "Sedang ditinjau",
      title: "Tahap 1 · Peran Pengusul",
    },
    {
      description: stage2Description,
      key: "stage2",
      state: stage2State,
      statusLabel: stage2Label,
      title: "Tahap 2 · Peran Peninjau",
    },
  ];
}

export function canOpenGate2Decision(data: ApprovalGateData): boolean {
  return (
    data.role === "peninjau" &&
    data.canAuthorizeReviewer &&
    data.gate1Submitted &&
    data.endorsement.uploaded &&
    !data.gate2Authorized &&
    !data.gate2Rejected
  );
}

export function canAuthorizeGate2(
  data: ApprovalGateData,
  confirmed: boolean,
): boolean {
  return canOpenGate2Decision(data) && confirmed;
}

export function reviewerHint(data: ApprovalGateData): string {
  if (data.gate2Authorized || data.gate2Rejected) {
    return "";
  }
  if (data.role === "peninjau") {
    if (!data.canAuthorizeReviewer) {
      return (
        data.roleNotice ??
        "Hanya peninjau yang ditugaskan yang dapat mengotorisasi pengiriman."
      );
    }
    if (!data.gate1Submitted) {
      return "Aktif setelah Pengusul menyimpan persetujuan tahap 1.";
    }
    if (!data.endorsement.uploaded) {
      return "Aktif setelah halaman pengesahan diunggah dan Pengusul menyetujui.";
    }
    return "Semua syarat terpenuhi. Siap disahkan ke Riwayat.";
  }
  if (!data.gate1Submitted) {
    return "Aktif setelah halaman pengesahan diunggah dan Pengusul menyetujui.";
  }
  if (!data.endorsement.uploaded) {
    return "Menunggu unggahan halaman pengesahan dari Pengusul.";
  }
  return "Menunggu peninjau yang ditugaskan.";
}

export function gate2DialogSummary(
  data: ApprovalGateData,
): Gate2SummaryRow[] {
  const readiness = buildReadiness(data);
  const clock = shortWibClock(data.gate1SubmittedLabel);
  const pengusulValue = [data.pengusulName, clock].filter(Boolean).join(" · ");
  const outputValue =
    data.outputFiles[0] ??
    data.finalPackage?.filename ??
    `Paket final ${data.nextVersion}`;
  return [
    { label: "Persetujuan Pengusul", value: pengusulValue },
    {
      label: "Syarat wajib",
      value: `${readiness.requiredDone} / ${readiness.requiredTotal} terpenuhi`,
    },
    { label: "Berkas keluaran", value: outputValue },
  ];
}

export function gate1SuccessMessage(status: RunStatus): string {
  if (status === "awaiting_gate2") {
    return "Keputusan Gerbang 1 tersimpan. Menunggu otorisasi peninjau.";
  }
  if (status === "running") {
    return "Keputusan Gerbang 1 tersimpan; agen melanjutkan pemeriksaan.";
  }
  return "Keputusan Gerbang 1 tersimpan dan tercatat.";
}

/** Keputusan per temuan hanya boleh disentuh Pengusul sebelum Gerbang 1 disimpan. */
export function isGate1Editable(data: ApprovalGateData): boolean {
  return data.role === "pengusul" && !data.gate1Submitted;
}

/** Unggahan pengesahan milik Pengusul dan tidak relevan setelah Gerbang 2 diputus. */
export function canUploadEndorsement(data: ApprovalGateData): boolean {
  return (
    data.role === "pengusul" &&
    !data.gate2Authorized &&
    !data.gate2Rejected
  );
}

export type Gate2BuildResult =
  | { ok: true; input: Gate2Request }
  | { ok: false; error: string };

/** Memvalidasi keputusan Gerbang 2 sebelum dikirim ke server. */
export function buildGate2Request(
  data: ApprovalGateData,
  confirmed: boolean,
  decision: Gate2Request["decision"],
  note: string,
): Gate2BuildResult {
  if (!canOpenGate2Decision(data)) {
    return {
      error:
        reviewerHint(data) ||
        "Otorisasi belum dapat dilakukan pada keadaan gerbang ini.",
      ok: false,
    };
  }
  if (note.length > NOTE_MAX_CHARS) {
    return {
      error: `Catatan maksimum ${NOTE_MAX_CHARS} karakter.`,
      ok: false,
    };
  }
  const normalizedNote = normalizeNote(note);
  if (decision === "authorize" && !confirmed) {
    return {
      error: "Centang pernyataan peninjau sebelum mengesahkan berkas akhir.",
      ok: false,
    };
  }
  if (decision === "reject" && !normalizedNote) {
    return { error: "Tuliskan alasan penolakan pengiriman.", ok: false };
  }
  return { input: { decision, note: normalizedNote }, ok: true };
}
