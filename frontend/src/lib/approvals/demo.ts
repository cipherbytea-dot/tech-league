import type { Gate2Package } from "@/lib/api/types";
import { DEMO_PROJECT } from "@/lib/tracking/demo";

import { formatWibDateTime } from "./format";
import {
  emptyEndorsement,
  initialDecisions,
  type ApprovalDecisionState,
  type ApprovalFindingView,
  type ApprovalGateData,
  type ApprovalRole,
  type ApprovalScenario,
  type EndorsementState,
} from "./model";

export const DEMO_PENGUSUL_NAME = "Dr. Rina Kusuma";
export const DEMO_PENINJAU_NAME = "Prof. Hendra Wijaya";
export const DEMO_GATE1_SUBMITTED_AT = "2026-12-11T12:22:00Z";
export const DEMO_ENDORSEMENT_UPLOADED_AT = "2026-12-11T12:30:00Z";
export const DEMO_GATE2_AUTHORIZED_AT = "2026-12-11T13:05:00Z";
export const DEMO_ENDORSEMENT_FILENAME = "Halaman_Pengesahan_LPPM_TTD.pdf";
export const DEMO_ENDORSEMENT_SIZE = 248 * 1024;
export const DEMO_ENDORSEMENT_NOTE =
  "Halaman pengesahan sudah ditandatangani Ketua LPPM tertanggal 11 Des 2026 dan siap disatukan ke berkas final v3.";
export const DEMO_OUTPUT_FILES = [
  "Proposal_PDP2026_v3_Final.docx",
  "Lampiran_Riwayat_Audit.pdf",
];
export const DEMO_FINAL_PACKAGE: Gate2Package = {
  filename: "paket_v3.zip",
  sha256: "demo-paket-v3-sintetis",
  size_bytes: 524288,
};
export const DEMO_FIRST_NOTE =
  "Pos sewa sensor tambahan dikurangi Rp 3.500.000 pada tabel rincian biaya halaman 14.";

export const DEMO_APPROVAL_FINDINGS: ApprovalFindingView[] = [
  {
    editableProposal: null,
    id: "demo-approval-finding-01",
    metadata:
      "Ditandai Revisi dari Ruang Kerja · Panduan hal. 8 · Draf hal. 14",
    newLabel: "Baru (v3 · Setelah revisi)",
    newText:
      "Total RAB: Rp 48.500.000 (sesuai pagu maks. Rp 50.000.000)",
    oldLabel: "Lama (v2 · Draf awal)",
    oldText:
      "Total RAB: Rp 52.000.000 (lebih Rp 2.000.000 dari pagu)",
    severity: "penggugur",
    suggestedAction: "Sesuaikan rincian anggaran pada tabel RAB.",
    title: "Sesuaikan total anggaran ke batas skema",
  },
  {
    editableProposal: null,
    id: "demo-approval-finding-02",
    metadata: "Daftar Pustaka #7 · Draf hal. 19 · Terverifikasi DOAJ",
    newLabel: "Baru (v3 · Rujukan pengganti)",
    newText:
      "Pratama, A. & Sari, D. (2023). Pemantauan Kualitas Air Tambak Berbasis LoRa. Jurnal Ilmu Kelautan Tropis.",
    oldLabel: "Lama (v2 · Bermasalah)",
    oldText:
      "Wijaya, B. et al. (2021). Water Quality IoT Mesh. DOI: 10.1016/j.aqua.2021.04.012",
    severity: "penggugur",
    suggestedAction: "Ganti rujukan #7 dengan artikel aktif yang terverifikasi.",
    title: "Ganti rujukan #7 yang ditarik penerbit",
  },
  {
    editableProposal: {
      action: "set_line_spacing",
      params: { value: 1.5 },
    },
    id: "demo-approval-finding-03",
    metadata:
      "Perbaikan Otomatis Word · Panduan hal. 5 · Draf hal. 2–17",
    newLabel: "Baru (v3 · Pratinjau pasti)",
    newText:
      "Spasi baris: 1.50 · Panjang draf: 20 halaman (batas 20)",
    oldLabel: "Lama (v2)",
    oldText: "Spasi baris: 1.15 · Panjang draf: 19 halaman",
    severity: "catatan",
    suggestedAction: "Atur spasi baris badan teks menjadi 1,5.",
    title: "Ubah spasi baris badan teks menjadi 1.5",
  },
];

function demoDecisions(): Record<string, ApprovalDecisionState> {
  const decisions = initialDecisions(DEMO_APPROVAL_FINDINGS);
  const first = decisions["demo-approval-finding-01"];
  if (first) {
    decisions["demo-approval-finding-01"] = { ...first, note: DEMO_FIRST_NOTE };
  }
  return decisions;
}

function demoEndorsement(uploaded: boolean): EndorsementState {
  if (!uploaded) {
    return emptyEndorsement();
  }
  return {
    createdAt: DEMO_ENDORSEMENT_UPLOADED_AT,
    filename: DEMO_ENDORSEMENT_FILENAME,
    note: DEMO_ENDORSEMENT_NOTE,
    sizeBytes: DEMO_ENDORSEMENT_SIZE,
    uploaded: true,
    versionLabel: "v3",
  };
}

export function demoApprovalData(
  scenario: ApprovalScenario,
  role: ApprovalRole,
): ApprovalGateData {
  const submitted = scenario !== "pengusul";
  const authorized = scenario === "terkirim";
  const rejected = scenario === "ditolak";
  return {
    canAuthorizeReviewer: true,
    contextNotice: null,
    daysRemaining: DEMO_PROJECT.days_remaining_wib,
    decisions: demoDecisions(),
    draftFormat: "docx",
    draftVersion: "v2",
    endorsement: demoEndorsement(submitted),
    finalPackage: authorized ? DEMO_FINAL_PACKAGE : null,
    findings: DEMO_APPROVAL_FINDINGS,
    gate1Submitted: submitted,
    gate1SubmittedLabel: submitted
      ? formatWibDateTime(DEMO_GATE1_SUBMITTED_AT)
      : null,
    gate2Authorized: authorized,
    gate2AuthorizedLabel: authorized
      ? formatWibDateTime(DEMO_GATE2_AUTHORIZED_AT)
      : null,
    gate2Rejected: rejected,
    nextVersion: "v3",
    outputFiles: DEMO_OUTPUT_FILES,
    pengusulName: DEMO_PENGUSUL_NAME,
    peninjauName: DEMO_PENINJAU_NAME,
    projectId: DEMO_PROJECT.id,
    referenceSummary: {
      available: true,
      review: 2,
      total: 15,
      verified: 13,
    },
    role,
    roleNotice: null,
    schemeName: DEMO_PROJECT.scheme_name,
    title: DEMO_PROJECT.title,
  };
}
