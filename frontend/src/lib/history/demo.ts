import type {
  ArtifactItem,
  AuditLogItem,
  MonitoringJobItem,
  ProjectDetail,
  ProjectRunItem,
  Reference,
  RevisionDiff,
} from "@/lib/api/types";
import { DEMO_SCHEME_NAMES } from "@/lib/demoSchemes";

import type { CompareData, HistoryData } from "./model";

export const DEMO_HISTORY_NOW = new Date("2026-12-13T05:00:00Z");

const PROJECT_ID = "demo-pdp-2026";

const DEMO_PROJECT: ProjectDetail = {
  id: PROJECT_ID,
  title:
    "Deteksi Dini Kualitas Air Tambak Berbasis Sensor IoT Hemat Daya",
  scheme_code: "PDP-2026",
  scheme_name: DEMO_SCHEME_NAMES["PDP-2026"],
  institution: "Universitas Contoh",
  status: "submitted",
  deadline_at: "2026-12-19T16:59:00Z",
  deadline_label: "19 Des 2026, 23.59 WIB",
  days_remaining_wib: 6,
  penggugur_open: 0,
  catatan_open: 0,
  readiness_score: 100,
  latest_run_id: "demo-run-v3",
  data_consent_at: "2026-12-10T05:40:00Z",
  retention_expires_at: "2026-12-19T05:00:00Z",
  created_at: "2026-12-10T05:30:00Z",
  updated_at: "2026-12-12T12:45:00Z",
  awaiting_approval: false,
  documents: [
    {
      id: "demo-doc-v1",
      kind: "draft",
      version_label: "v1",
      original_filename: "Draf_Proposal_Awal.pdf",
      size_bytes: 812345,
      page_count: 19,
      note: null,
      created_at: "2026-12-10T07:05:00Z",
    },
    {
      id: "demo-doc-v2",
      kind: "draft",
      version_label: "v2",
      original_filename: "Draf_Proposal_v2.docx",
      size_bytes: 1210000,
      page_count: 19,
      note: null,
      created_at: "2026-12-11T12:10:00Z",
    },
    {
      id: "demo-doc-v3",
      kind: "draft",
      version_label: "v3",
      original_filename: "Proposal_PDP2026_v3_Final.docx",
      size_bytes: 1480000,
      page_count: 20,
      note: null,
      created_at: "2026-12-12T12:45:00Z",
    },
  ],
};

const DEMO_RUNS: ProjectRunItem[] = [
  {
    id: "demo-run-v3",
    status: "completed",
    created_at: "2026-12-11T19:45:00Z",
    penggugur_open: 1,
    catatan_open: 1,
    finding_count: 2,
    readiness_score: 75,
    revision_id: "demo-revision-v3",
    version_label: "v3",
    document_format: "docx",
    filename: "Proposal_PDP2026_v3_Final.docx",
    base_document_id: "demo-doc-v2",
    output_document_id: "demo-doc-v3",
    is_final: true,
    finding_codes: ["ANGGARAN_MELEBIHI_BATAS", "SPASI_BARIS"],
    fixed_codes: [
      "PENGESAHAN_HILANG",
      "REFERENSI_BELUM_TERVERIFIKASI",
    ],
  },
  {
    id: "demo-run-v2",
    status: "completed",
    created_at: "2026-12-11T12:10:00Z",
    penggugur_open: 2,
    catatan_open: 3,
    finding_count: 5,
    readiness_score: 40,
    revision_id: "demo-revision-v2",
    version_label: "v2",
    document_format: "docx",
    filename: "Draf_Proposal_v2.docx",
    base_document_id: "demo-doc-v1",
    output_document_id: "demo-doc-v2",
    is_final: false,
    finding_codes: [
      "ANGGARAN_MELEBIHI_BATAS",
      "PENGESAHAN_HILANG",
      "REFERENSI_BELUM_TERVERIFIKASI",
      "SPASI_BARIS",
      "SITASI_PUSTAKA_TAK_DIKUTIP",
    ],
    fixed_codes: ["ISTILAH_ASING", "DURASI_TIDAK_KONSISTEN"],
  },
  {
    id: "demo-run-v1",
    status: "completed",
    created_at: "2026-12-10T07:05:00Z",
    penggugur_open: 3,
    catatan_open: 5,
    finding_count: 8,
    readiness_score: 15,
    revision_id: null,
    version_label: "v1",
    document_format: "pdf",
    filename: "Draf_Proposal_Awal.pdf",
    base_document_id: "demo-doc-v1",
    output_document_id: null,
    is_final: false,
    finding_codes: [
      "ANGGARAN_MELEBIHI_BATAS",
      "DURASI_TIDAK_KONSISTEN",
      "ISTILAH_ASING",
      "PENGESAHAN_HILANG",
      "REFERENSI_BELUM_TERVERIFIKASI",
      "SITASI_PUSTAKA_TAK_DIKUTIP",
      "SPASI_BARIS",
      "SITASI_TANPA_RUJUKAN",
    ],
    fixed_codes: [],
  },
];

function makeReference(
  number: number,
  status: Reference["status"],
  title: string,
  doi: string | null = null,
): Reference {
  return {
    id: `demo-history-ref-${String(number).padStart(2, "0")}`,
    raw_text: `${title}. Referensi sintetis untuk demo.`,
    doi,
    title,
    authors: `Tim Sintetis ${number}`,
    year: 2024,
    journal: "Jurnal Contoh Terapan",
    status,
    verified_via: status === "verified" ? "crossref" : null,
    metadata_match: status === "verified" ? {
      title: 0.98,
      authors: 0.96,
      journal: 0.94,
      year_match: true,
    } : null,
    retraction_note:
      status === "problem" ? "Ditarik oleh penerbit (18 Agu 2024)" : null,
    checked_at: "2026-12-12T05:45:00Z",
  };
}

const DEMO_REFERENCES: Reference[] = [
  makeReference(1, "verified", "Sensor Kualitas Air Hemat Daya", "10.5555/demo.01"),
  makeReference(2, "verified", "Jaringan Sensor Akuakultur", "10.5555/demo.02"),
  makeReference(3, "verified", "Pemantauan Salinitas Tambak", "10.5555/demo.03"),
  makeReference(4, "verified", "Kalibrasi Instrumen Air", "10.5555/demo.04"),
  makeReference(5, "verified", "Analisis Kualitas Air Periodik", "10.5555/demo.05"),
  makeReference(6, "verified", "Teknologi Sensor Akuakultur", "10.5555/demo.06"),
  makeReference(7, "problem", "Sensor Salinitas Tambak", "10.5555/demo.07"),
  makeReference(8, "verified", "Pengeltersan Air Tambak", "10.5555/demo.08"),
  makeReference(9, "review", "Metode Pemantauan Airshore", "10.5555/demo.09"),
  makeReference(10, "verified", "Model Kualitas Air Berbasis IoT", "10.5555/demo.10"),
  makeReference(11, "verified", "Studi Ketahanan Sensor Air", "10.5555/demo.11"),
  makeReference(12, "review", "Prosiding Lokal Kualitas Air"),
  makeReference(13, "verified", "Evaluasi Sistem Pemantauan", "10.5555/demo.13"),
  makeReference(14, "verified", "Pengelolaan Air Berbasis Sensor", "10.5555/demo.14"),
  makeReference(15, "verified", "Monitoring Tambak Berkelanjutan", "10.5555/demo.15"),
];

const DEMO_MONITORING_JOBS: MonitoringJobItem[] = DEMO_REFERENCES.map(
  (reference, index) => ({
    reference_id: reference.id,
    next_run_at: `2026-12-${String(12 + (index % 2)).padStart(2, "0")}T05:00:00Z`,
    last_run_at: "2026-12-12T05:45:00Z",
    last_status: reference.status,
    is_active: true,
  }),
);

const DEMO_AUDIT: AuditLogItem[] = [
  {
    id: "audit-01",
    action: "project.created",
    actor: { id: "demo-owner", full_name: "Dr. Rina Kusuma", role: "peneliti" },
    target_type: "project",
    target_id: PROJECT_ID,
    metadata: {},
    created_at: "2026-12-10T05:30:00Z",
  },
  {
    id: "audit-02",
    action: "consent.granted",
    actor: { id: "demo-owner", full_name: "Dr. Rina Kusuma", role: "peneliti" },
    target_type: "project",
    target_id: PROJECT_ID,
    metadata: { retention_days: 7 },
    created_at: "2026-12-10T05:40:00Z",
  },
  {
    id: "audit-03",
    action: "document.uploaded",
    actor: { id: "demo-owner", full_name: "Dr. Rina Kusuma", role: "peneliti" },
    target_type: "document",
    target_id: "demo-doc-v1",
    metadata: { kind: "draft", size_bytes: 812345 },
    created_at: "2026-12-10T07:05:00Z",
  },
  {
    id: "audit-04",
    action: "run.completed",
    actor: { id: "demo-owner", full_name: "Dr. Rina Kusuma", role: "peneliti" },
    target_type: "run",
    target_id: "demo-run-v1",
    metadata: { finding_count: 8 },
    created_at: "2026-12-10T07:15:00Z",
  },
  {
    id: "audit-05",
    action: "document.uploaded",
    actor: { id: "demo-owner", full_name: "Dr. Rina Kusuma", role: "peneliti" },
    target_type: "document",
    target_id: "demo-doc-v2",
    metadata: { kind: "draft", size_bytes: 1210000 },
    created_at: "2026-12-11T12:10:00Z",
  },
  {
    id: "audit-06",
    action: "revision.written",
    actor: { id: null, full_name: "Sistem Telisik", role: null },
    target_type: "revision",
    target_id: "demo-revision-v2",
    metadata: { changed: 2, skipped: 0, warnings: 0 },
    created_at: "2026-12-11T12:20:00Z",
  },
  {
    id: "audit-07",
    action: "final_approval.decided",
    actor: { id: "demo-owner", full_name: "Dr. Rina Kusuma", role: "peneliti" },
    target_type: "run",
    target_id: "demo-run-v3",
    metadata: { accepted: 4, edited: 1, rejected: 0 },
    created_at: "2026-12-11T19:20:00Z",
  },
  {
    id: "audit-08",
    action: "revision.written",
    actor: { id: null, full_name: "Sistem Telisik", role: null },
    target_type: "revision",
    target_id: "demo-revision-v3",
    metadata: { changed: 4, skipped: 0, warnings: 0 },
    created_at: "2026-12-11T19:35:00Z",
  },
  {
    id: "audit-09",
    action: "package.sent",
    actor: { id: null, full_name: "Sistem Telisik", role: null },
    target_type: "artifact",
    target_id: "demo-artifact-package",
    metadata: { artifact_id: "demo-artifact-package" },
    created_at: "2026-12-11T19:40:00Z",
  },
  {
    id: "audit-10",
    action: "artifact.report_generated",
    actor: { id: null, full_name: "Sistem Telisik", role: null },
    target_type: "artifact",
    target_id: "demo-artifact-pdf",
    metadata: { artifact_id: "demo-artifact-pdf" },
    created_at: "2026-12-11T19:45:00Z",
  },
  {
    id: "audit-11",
    action: "monitoring.alert_created",
    actor: { id: null, full_name: "Sistem Telisik", role: null },
    target_type: "reference",
    target_id: "demo-history-ref-07",
    metadata: { kind: "retraction" },
    created_at: "2026-12-12T05:45:00Z",
  },
];

const DEMO_ARTIFACTS: ArtifactItem[] = [
  {
    id: "demo-artifact-pdf",
    run_id: "demo-run-v3",
    kind: "report_pdf",
    sha256: "demo-sha256-lampiran-riwayat-audit",
    size_bytes: 204800,
    created_at: "2026-12-11T19:45:00Z",
  },
  {
    id: "demo-artifact-docx",
    run_id: "demo-run-v3",
    kind: "revision_docx",
    sha256: "demo-sha256-revisi-v3",
    size_bytes: 1480000,
    created_at: "2026-12-11T19:45:00Z",
  },
  {
    id: "demo-artifact-package",
    run_id: "demo-run-v3",
    kind: "package_zip",
    sha256: "demo-sha256-paket-v3",
    size_bytes: 524288,
    created_at: "2026-12-11T19:40:00Z",
  },
];

export function demoHistoryData(): HistoryData {
  return {
    artifacts: DEMO_ARTIFACTS,
    audit: DEMO_AUDIT,
    monitoring: {
      alerts: [
        {
          id: "demo-alert-01",
          reference_id: "demo-history-ref-07",
          kind: "retraction",
          message: "Artikel ditarik oleh penerbit.",
          acknowledged_at: null,
          created_at: "2026-12-12T05:45:00Z",
        },
      ],
      jobs: DEMO_MONITORING_JOBS,
    },
    project: DEMO_PROJECT,
    references: DEMO_REFERENCES,
    role: "peneliti",
    runs: DEMO_RUNS,
  };
}

const DEMO_DIFF: RevisionDiff = {
  revision_id: "demo-revision-v3",
  base: {
    document_id: "demo-doc-v2",
    version_label: "v2",
    filename: "Draf_Proposal_v2.docx",
  },
  output: {
    document_id: "demo-doc-v3",
    version_label: "v3",
    filename: "Proposal_PDP2026_v3_Final.docx",
  },
  changes: [
    {
      finding_id: "finding-budget",
      element: "total_anggaran",
      locator: { section: 0 },
      before: "Total RAB: Rp 52.000.000 (lebih Rp 2.000.000 dari pagu)",
      after: "Total RAB: Rp 48.500.000 (sesuai pagu maks. Rp 50.000.000)",
      confidence: "pasti",
    },
    {
      finding_id: "finding-reference",
      element: "referensi_7",
      locator: { section: 1 },
      before: "Wijaya et al. (2021) — Water Quality IoT Mesh",
      after: "Pratama, A. & Sari, D. (2023) — Pemantauan Kualitas Air Tambak Berbasis LoRa",
      confidence: "pasti",
    },
    {
      finding_id: "finding-spacing",
      element: "spasi_baris",
      locator: { section: 2 },
      before: "Spasi baris: 1.15 · Panjang draf: 19 halaman",
      after: "Spasi baris: 1.50 · Panjang draf: 20 halaman (batas 20)",
      confidence: "pasti",
    },
    {
      finding_id: "finding-margin",
      element: "margin_kiri",
      locator: { section: 0 },
      before: "Margin kiri: 2,0 cm",
      after: "Margin kiri: 3,0 cm · Terlampaui",
      confidence: "pasti",
    },
  ],
  summary: { changed: 4, skipped: 0, warnings: 0 },
};

export function demoCompareData(): CompareData {
  return { diff: DEMO_DIFF, project: DEMO_PROJECT, role: "peneliti" };
}
