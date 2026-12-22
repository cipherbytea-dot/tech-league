import type {
  ApprovalFinding,
  Confidence,
  Finding,
  Severity,
} from "@/lib/api/types";
import type {
  FindingGroups,
  FindingSource,
  FindingView,
  TextBadge,
  TriageSummary,
  WorkspaceAgentStep,
} from "./model";

export const CONFIDENCE_LABELS: Record<Confidence, string> = {
  pasti: "Pemeriksaan pasti",
  perkiraan: "Perkiraan (PDF)",
  model: "Perkiraan model",
};

const CONFIDENCE_SHORT: Record<Confidence, string> = {
  pasti: "Pemeriksaan pasti",
  perkiraan: "Perkiraan",
  model: "Model",
};

export const SEVERITY_LABELS: Record<Severity, string> = {
  penggugur: "Wajib Diperbaiki",
  catatan: "Saran Perbaikan",
};

function categoryFromText(text: string): string {
  const upper = text.toUpperCase();
  if (
    ["ANGGARAN", "BIAYA", "ANGKA", "DURASI", "ANGGOTA"].some((key) =>
      upper.includes(key),
    )
  ) {
    return "Hitungan angka";
  }
  if (upper.includes("SITASI") || upper.includes("KUTIPAN")) {
    return "Lintas-cek sitasi";
  }
  if (
    ["PUSTAKA", "REFERENSI", "DITARIK", "RETRACT"].some((key) =>
      upper.includes(key),
    )
  ) {
    return "Verifikasi pustaka";
  }
  if (upper.includes("JUDUL")) {
    return "Pemeriksaan judul";
  }
  if (
    ["HALAMAN", "PENGESAHAN", "BAGIAN", "METODE", "KELENGKAPAN"].some((key) =>
      upper.includes(key),
    )
  ) {
    return "Kelengkapan bagian";
  }
  if (
    ["MARGIN", "HURUF", "SPASI", "UKURAN", "FORMAT", "TEPI"].some((key) =>
      upper.includes(key),
    )
  ) {
    return "Format naskah";
  }
  return "Pemeriksaan dokumen";
}

export function findingCategoryLabel(view: FindingView): string {
  return categoryFromText(`${view.code ?? ""} ${view.title}`);
}

export function findingMetaLabel(view: FindingView): string {
  if (view.source === "approvals") {
    return "Ringkasan Persetujuan Final";
  }
  if (!view.confidence) {
    return "Rincian belum lengkap";
  }
  return `${CONFIDENCE_LABELS[view.confidence]} · ${findingCategoryLabel(view)}`;
}

export function findingListBadge(view: FindingView): TextBadge {
  if (view.severity === "penggugur") {
    const text = `${view.code ?? ""} ${view.title}`.toLowerCase();
    const retracted =
      text.includes("ditarik") ||
      text.includes("retract") ||
      text.includes("referensi_ditarik");
    return retracted
      ? { label: "Bermasalah", tone: "error" }
      : { label: "Wajib", tone: "error" };
  }
  return view.proposalAction
    ? { label: "Bisa diperbaiki", tone: "primary" }
    : { label: "Saran", tone: "neutral" };
}

export function findingDetailBadge(view: FindingView): TextBadge {
  return {
    label: SEVERITY_LABELS[view.severity],
    tone: view.severity === "penggugur" ? "error" : "warning",
  };
}

export function guidePageLabel(page: number | null): string {
  return page === null ? "Tidak disebutkan" : `Hal. ${page}`;
}

export function draftPageLabel(page: number | null): string {
  return page === null ? "Seluruh draf" : `Hal. ${page}`;
}

export function findingListSubtitle(view: FindingView): string {
  if (view.listSubtitle) {
    return view.listSubtitle;
  }
  if (view.source === "approvals") {
    return "Ringkasan persetujuan · rincian bukti belum tersedia";
  }
  const parts: string[] = [];
  if (view.guidePage !== null) {
    parts.push(`Panduan hal. ${view.guidePage}`);
  }
  parts.push(view.draftPage === null ? "Seluruh draf" : `Draf hal. ${view.draftPage}`);
  if (view.confidence) {
    parts.push(CONFIDENCE_SHORT[view.confidence]);
  }
  return parts.join(" · ");
}

export function findingDetailNote(view: FindingView): string {
  if (view.detailNote) {
    return view.detailNote;
  }
  if (view.source === "approvals") {
    return view.suggestedAction
      ? `Usulan tindakan: ${view.suggestedAction}`
      : "Temuan ini hanya tersedia sebagai ringkasan dari daftar persetujuan.";
  }
  if (view.proposalAction) {
    return "Usulan perbaikan dapat ditinjau di layar Persetujuan Final sebelum diterapkan.";
  }
  return "Temuan ini perlu ditinjau manual; tidak ada usulan otomatis.";
}

export interface FindingViewInput
  extends Omit<FindingView, "source" | "suggestedAction" | "aiNote"> {
  source?: FindingSource;
  suggestedAction?: string | null;
  aiNote?: string | null;
}

/** Menyusun tampilan temuan dari data sintetis atau adaptor API. */
export function makeFindingView(input: FindingViewInput): FindingView {
  return {
    ...input,
    aiNote: input.aiNote ?? null,
    source: input.source ?? "findings",
    suggestedAction: input.suggestedAction ?? null,
  };
}

export function fromFinding(finding: Finding): FindingView {
  const excerpt = finding.evidence?.excerpt ?? null;
  return {
    id: finding.id,
    code: finding.code,
    title: finding.title,
    description: finding.description,
    severity: finding.severity,
    confidence: finding.confidence,
    status: finding.status,
    guidePage: finding.evidence?.guide_page ?? null,
    draftPage: finding.evidence?.draft_page ?? null,
    excerpt,
    proposalAction: finding.proposal?.action ?? null,
    ruleQuote: null,
    ruleNote: finding.description,
    draftQuote: excerpt,
    draftNote: null,
    detailNote: null,
    listSubtitle: null,
    suggestedAction: null,
    source: "findings",
    revisionNotePrefill: null,
    aiNote: finding.ai_note ?? null,
  };
}

export function fromApprovalFinding(approval: ApprovalFinding): FindingView {
  return {
    id: approval.finding_id,
    code: null,
    title: approval.title,
    description: null,
    severity: approval.severity,
    confidence: null,
    status: null,
    guidePage: null,
    draftPage: null,
    excerpt: null,
    proposalAction: null,
    ruleQuote: null,
    ruleNote: null,
    draftQuote: null,
    draftNote: null,
    detailNote: null,
    listSubtitle: null,
    suggestedAction: approval.suggested_action,
    source: "approvals",
    revisionNotePrefill: null,
    aiNote: null,
  };
}

export function groupFindings(views: FindingView[]): FindingGroups {
  return {
    penggugur: views.filter((view) => view.severity === "penggugur"),
    catatan: views.filter((view) => view.severity === "catatan"),
  };
}

export function summarizeFindings(views: FindingView[]): TriageSummary {
  const groups = groupFindings(views);
  return {
    penggugur: groups.penggugur.length,
    catatan: groups.catatan.length,
  };
}

export function agentStepsFromPlan(
  plan: WorkspaceAgentStep[],
): WorkspaceAgentStep[] {
  return [...plan].sort((left, right) => left.step - right.step);
}
