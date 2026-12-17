import type { AuditEntry } from "@/lib/api/types";
import { DEMO_PROJECT } from "@/lib/tracking/demo";

import { auditEntryViews } from "./audit";
import { deleteChecklist } from "./delete";
import { formatWibDateTime, retentionFrom } from "./format";
import {
  APPENDIX_DISCLAIMER,
  type AuditEntryView,
  type ComparisonView,
  type HistoryData,
  type HistoryScenario,
  type HistoryVersion,
  type MonitoringRow,
  type MonitoringView,
} from "./model";
import { monitoringDetailLabel, monitoringSummaryLabel } from "./monitoring";
import { compareOptionsFor } from "./versions";

export const DEMO_HISTORY_NOW = "2026-12-13T03:00:00Z";
export const DEMO_CONSENT_AT = DEMO_PROJECT.data_consent_at;
export const DEMO_RETENTION_AT = DEMO_PROJECT.retention_expires_at;
export const DEMO_APPENDIX_ID = "TLSK-2026-PDP-014";

const V1_AT = "2026-12-10T07:05:00Z";
const V2_AT = "2026-12-11T11:10:00Z";
const V3_AT = "2026-12-11T19:45:00Z";
const AUDIT_GATE1_AT = "2026-12-11T12:22:00Z";
const AUDIT_RUN_DONE_AT = "2026-12-11T11:15:00Z";

export const DEMO_HISTORY_VERSIONS: HistoryVersion[] = [
  {
    compareKey: null,
    createdAt: V1_AT,
    dateLabel: formatWibDateTime(V1_AT),
    documentId: "demo-draft-v1",
    filename: "Draf_Proposal_v1.pdf",
    findingCodes: ["MARGIN_KIRI_MIN", "SPASI_BARIS"],
    fixedCodes: [],
    footerMeta: null,
    formatLabel: "PDF · Perkiraan",
    id: "demo-version-v1",
    isFinal: false,
    statusLabel: "Perkiraan",
    statusTone: "neutral",
    summary:
      "Pemeriksaan awal kelengkapan bab dan format perkiraan dari berkas PDF sebelum diunggah ulang dalam format Word.",
    title: "Unggahan Awal PDF",
    version: "v1",
  },
  {
    compareKey: "v2-v3",
    createdAt: V2_AT,
    dateLabel: formatWibDateTime(V2_AT),
    documentId: "demo-draft-v2",
    filename: "Draf_Proposal_v2.docx",
    findingCodes: [
      "ANGGARAN_MELEBIHI_BATAS",
      "REFERENSI_DITARIK",
      "PENGESAHAN_HILANG",
      "SPASI_BARIS",
    ],
    fixedCodes: ["MARGIN_KIRI_MIN"],
    footerMeta: null,
    formatLabel: "Word · Pasti",
    id: "demo-version-v2",
    isFinal: false,
    statusLabel: "Pasti",
    statusTone: "neutral",
    summary:
      "Ditemukan 3 temuan wajib diperbaiki (batas anggaran, 1 rujukan ditarik penerbit, halaman pengesahan) dan 5 saran format.",
    title: "Pemeriksaan Draf Word",
    version: "v2",
  },
  {
    compareKey: null,
    createdAt: V3_AT,
    dateLabel: formatWibDateTime(V3_AT),
    documentId: "demo-draft-v3",
    filename: "Proposal_PDP2026_v3_Final.docx",
    findingCodes: [],
    fixedCodes: [
      "ANGGARAN_MELEBIHI_BATAS",
      "REFERENSI_DITARIK",
      "PENGESAHAN_HILANG",
      "SPASI_BARIS",
    ],
    footerMeta:
      "Pengusul: Dr. Rina Kusuma (19.22 WIB) · Peninjau: Prof. Hendra Wijaya (02.45 WIB)",
    formatLabel: "v3 · Final Disahkan",
    id: "demo-version-v3",
    isFinal: true,
    statusLabel: "Terkirim",
    statusTone: "success",
    summary:
      "Spasi baris dirapikan (1.15 → 1.50), RAB disesuaikan ke Rp 48.500.000, rujukan #7 diganti ke Pratama & Sari (2023), dan halaman pengesahan LPPM dilampirkan.",
    title: "Berkas Final Disahkan",
    version: "v3",
  },
];

export const DEMO_COMPARISON_V2_V3: ComparisonView = {
  available: true,
  baseDateLabel: formatWibDateTime(V2_AT),
  baseTitle: "v2 · Pemeriksaan Draf Word",
  baseVersion: "v2",
  changes: [
    {
      afterLabel: "Baru (v3)",
      afterText:
        "Total RAB: Rp 48.500.000 (sesuai pagu maks. Rp 50.000.000)",
      beforeLabel: "Lama (v2)",
      beforeText: "Total RAB: Rp 52.000.000 (lebih Rp 2.000.000 dari pagu)",
      id: "demo-change-1",
      meta: "Panduan hal. 8 · Draf hal. 14 · Disetujui Pengusul & Peninjau",
      statusLabel: "Selesai",
      statusTone: "success",
      title: "1. Penyesuaian Total Anggaran (RAB)",
    },
    {
      afterLabel: "Baru (v3)",
      afterText:
        "Pratama, A. & Sari, D. (2023). Pemantauan Kualitas Air Tambak Berbasis LoRa. Jurnal Ilmu Kelautan Tropis.",
      beforeLabel: "Lama (v2)",
      beforeText:
        "Wijaya, B. et al. (2021). Water Quality IoT Mesh. DOI: 10.1016/j.aqua.2021.04.012",
      id: "demo-change-2",
      meta: "Daftar Pustaka #7 · Draf hal. 19 · Terverifikasi DOAJ",
      statusLabel: "Selesai",
      statusTone: "success",
      title: "2. Penggantian Rujukan #7 yang Ditarik Penerbit",
    },
    {
      afterLabel: "Baru (v3)",
      afterText: "Spasi baris: 1.50 · Panjang draf: 20 halaman (batas 20)",
      beforeLabel: "Lama (v2)",
      beforeText: "Spasi baris: 1.15 · Panjang draf: 19 halaman",
      id: "demo-change-3",
      meta: "Perbaikan Otomatis Word · Panduan hal. 5 · Draf hal. 2–17",
      statusLabel: "Selesai",
      statusTone: "success",
      title: "3. Penyesuaian Spasi Baris Badan Teks",
    },
    {
      afterLabel: "Baru (v3)",
      afterText: "Halaman_Pengesahan_LPPM.pdf (1.2 MB · Terlampir)",
      beforeLabel: "Lama (v2)",
      beforeText: "Belum ada halaman pengesahan bertanda tangan",
      id: "demo-change-4",
      meta: "Panduan hal. 4 · Ditambahkan pada Tahap Persetujuan",
      statusLabel: "Selesai",
      statusTone: "success",
      title: "4. Lampiran Halaman Pengesahan LPPM",
    },
  ],
  key: "v2-v3",
  notice: null,
  outputDateLabel: formatWibDateTime(V3_AT),
  outputTitle: "v3 · Berkas Final Disahkan",
  outputVersion: "v3",
  summaryLabel: "4 perubahan disahkan",
};

const DEMO_COMPARISON_V1_V2: ComparisonView = {
  available: true,
  baseDateLabel: formatWibDateTime(V1_AT),
  baseTitle: "v1 · Unggahan Awal PDF",
  baseVersion: "v1",
  changes: [
    {
      afterLabel: "Baru (v2)",
      afterText: "Margin kiri 3,00 cm pada dokumen Word.",
      beforeLabel: "Lama (v1)",
      beforeText: "Margin kiri terukur 2,54 cm pada perkiraan PDF.",
      id: "demo-change-v1-1",
      meta: "Panduan hal. 5 · Draf hal. 1–18",
      statusLabel: "Selesai",
      statusTone: "success",
      title: "1. Penyesuaian Margin Kiri",
    },
  ],
  key: "v1-v2",
  notice: null,
  outputDateLabel: formatWibDateTime(V2_AT),
  outputTitle: "v2 · Pemeriksaan Draf Word",
  outputVersion: "v2",
  summaryLabel: "1 perubahan tercatat",
};

const DEMO_MONITORING_ROWS: MonitoringRow[] = [
  {
    citation: "#7 (Baru) Pratama & Sari (2023)",
    detail: "Jurnal Ilmu Kelautan Tropis · Pengganti di v3",
    isActive: true,
    lastCheckedLabel: "12 Des 2026, 03.00 WIB",
    referenceId: "demo-ref-07",
    source: "DOAJ",
    statusLabel: "Terverifikasi",
    statusTone: "success",
  },
  {
    citation: "#1 Chen et al. (2022)",
    detail: "DOI: 10.1109/JSEN.2022.3184910",
    isActive: true,
    lastCheckedLabel: "12 Des 2026, 03.00 WIB",
    referenceId: "demo-ref-01",
    source: "Crossref",
    statusLabel: "Terverifikasi",
    statusTone: "success",
  },
  {
    citation: "#9 Rahman (2020)",
    detail: "Prosiding Seminar Akuakultur Nasional",
    isActive: true,
    lastCheckedLabel: "12 Des 2026, 03.00 WIB",
    referenceId: "demo-ref-09",
    source: "OpenAlex",
    statusLabel: "Perlu Ditinjau",
    statusTone: "warning",
  },
];

function demoMonitoring(submitted: boolean): MonitoringView {
  if (!submitted) {
    return {
      activeJobs: 0,
      alerts: [],
      available: true,
      canAcknowledge: false,
      canRunNow: false,
      lastCheckedAt: null,
      lastCheckedLabel: "Belum ada pemeriksaan berkala",
      notice:
        "Pemantauan pustaka dimulai setelah proyek terkirim dan diotorisasi Peninjau.",
      rows: [],
      totalJobs: 0,
    };
  }
  return {
    activeJobs: 15,
    alerts: [],
    available: true,
    canAcknowledge: false,
    canRunNow: true,
    lastCheckedAt: "2026-12-11T20:00:00Z",
    lastCheckedLabel: "12 Des 2026, 03.00 WIB",
    notice: null,
    rows: DEMO_MONITORING_ROWS,
    totalJobs: 15,
  };
}

const DEMO_AUDIT_RAW: AuditEntry[] = [
  {
    action: "gate2.authorized",
    actor: {
      full_name: "Prof. Hendra Wijaya",
      id: "demo-reviewer",
      role: "peninjau",
    },
    created_at: V3_AT,
    id: "demo-audit-1",
    metadata: { from_version: "v2", to_version: "v3" },
    target_id: "demo-run-01",
    target_type: "run",
  },
  {
    action: "gate1.decided",
    actor: {
      full_name: "Dr. Rina Kusuma",
      id: "demo-owner",
      role: "pengusul",
    },
    created_at: AUDIT_GATE1_AT,
    id: "demo-audit-2",
    metadata: { approved: 4, from_version: "v2", to_version: "v3" },
    target_id: "demo-run-01",
    target_type: "run",
  },
  {
    action: "run.completed",
    actor: null,
    created_at: AUDIT_RUN_DONE_AT,
    id: "demo-audit-3",
    metadata: { checked: 15 },
    target_id: "demo-run-01",
    target_type: "run",
  },
  {
    action: "document.uploaded",
    actor: {
      full_name: "Dr. Rina Kusuma",
      id: "demo-owner",
      role: "pengusul",
    },
    created_at: V2_AT,
    id: "demo-audit-4",
    metadata: { consent: true, format: "docx", kind: "draft", version_label: "v2" },
    target_id: "demo-draft-v2",
    target_type: "document",
  },
];

function emptyAudit(): AuditEntryView[] {
  return [];
}

function withCompareKeys(versions: HistoryVersion[]): HistoryVersion[] {
  return versions.map((version, index) => {
    const newer = versions[index + 1];
    const isBeforeLatest = index === versions.length - 2;
    return {
      ...version,
      compareKey:
        isBeforeLatest && newer
          ? `${version.version}-${newer.version}`
          : null,
    };
  });
}

export function demoHistoryData(scenario: HistoryScenario): HistoryData {
  const submitted = scenario === "terkirim";
  const empty = scenario === "kosong";
  const versions = withCompareKeys(
    empty
      ? []
      : submitted
        ? DEMO_HISTORY_VERSIONS
        : DEMO_HISTORY_VERSIONS.slice(0, 2),
  );
  const monitoring = demoMonitoring(submitted);
  const retention = retentionFrom(
    DEMO_RETENTION_AT,
    DEMO_CONSENT_AT,
    DEMO_HISTORY_NOW,
  );
  const comparisons: Record<string, ComparisonView> = empty
    ? {}
    : submitted
      ? { "v1-v2": DEMO_COMPARISON_V1_V2, "v2-v3": DEMO_COMPARISON_V2_V3 }
      : { "v1-v2": DEMO_COMPARISON_V1_V2 };
  const audit = empty
    ? emptyAudit()
    : submitted
      ? auditEntryViews(DEMO_AUDIT_RAW)
      : auditEntryViews(DEMO_AUDIT_RAW.slice(1));
  const latest = versions[versions.length - 1] ?? null;
  const finalVersion = versions.find((version) => version.isFinal) ?? null;
  const latestVersion = latest?.version ?? "—";
  const formattedNow = formatWibDateTime(DEMO_HISTORY_NOW);

  return {
    appendix: {
      artifactId: null,
      changes: (submitted
        ? DEMO_COMPARISON_V2_V3.changes
        : empty
          ? []
          : DEMO_COMPARISON_V1_V2.changes
      ).map((change) => ({
        after: change.afterText,
        before: change.beforeText,
        label: change.title.replace(/^\d+\.\s*/, ""),
      })),
      complianceCards: [
        {
          label: "Format & Ukuran Halaman",
          tone: "success",
          value: "Margin 3-2-2-2 cm · Spasi 1.50 · 20/20 hal.",
        },
        {
          label: "Batas Anggaran (RAB)",
          tone: "success",
          value: "Rp 48.500.000 (pagu Rp 50.000.000)",
        },
        {
          label: "Status 15 Daftar Pustaka",
          tone: "success",
          value: "13 Terverifikasi · 2 Ditinjau · 0 Ditarik",
        },
        {
          label: "Halaman Pengesahan",
          tone: "success",
          value: "Terlampir (LPPM TTD)",
        },
      ],
      disclaimer: APPENDIX_DISCLAIMER,
      filename: "Lampiran_Riwayat_Audit.pdf",
      generatedLabel: formattedNow,
      id: DEMO_APPENDIX_ID,
      peninjauName: "Prof. Hendra Wijaya",
      pengusulName: "Dr. Rina Kusuma",
      projectTitle: DEMO_PROJECT.title,
      schemeName: DEMO_PROJECT.scheme_name,
      signatures: [
        {
          dateLabel: "11 Des 2026, 19.22 WIB",
          name: "Dr. Rina Kusuma",
          role: "Disetujui Pengusul",
        },
        {
          dateLabel: "12 Des 2026, 02.45 WIB",
          name: "Prof. Hendra Wijaya",
          role: "Disahkan Peninjau",
        },
      ],
      statusLabel: finalVersion ? "v3 Final Disahkan" : "Draf belum final",
      statusTone: finalVersion ? "success" : "neutral",
    },
    audit,
    auditNotice:
      audit.length === 0 ? "Belum ada aktivitas tercatat untuk proyek ini." : null,
    canManage: true,
    compareOptions: compareOptionsFor(versions),
    comparisons,
    deleted: false,
    finalArtifactId: null,
    finalDocumentId: finalVersion?.documentId ?? latest?.documentId ?? null,
    finalFilename:
      finalVersion?.filename ?? latest?.filename ?? null,
    latestChipLabel: latest
      ? `${latest.version} · ${latest.isFinal ? "Final Disahkan" : latest.statusLabel}`
      : "Belum ada versi",
    latestChipTone: latest?.isFinal ? "success" : "neutral",
    latestDetail: latest
      ? latest.isFinal
        ? "Disahkan Prof. Hendra Wijaya · 12 Des 2026"
        : latest.footerMeta ?? latest.dateLabel
      : "Unggah draf pertama untuk memulai riwayat.",
    latestVersion,
    monitoring,
    notices: [],
    projectId: DEMO_PROJECT.id,
    retention,
    schemeName: DEMO_PROJECT.scheme_name,
    subtitle: `Deteksi Dini Kualitas Air Tambak Berbasis Sensor IoT Hemat Daya — ${
      versions.length > 0
        ? `arsip versi ${versions[0]?.version}–${latest?.version}`
        : "belum ada versi tersimpan"
    }, pantauan status daftar pustaka setelah dikirim, dan jejak pemeriksaan.`,
    summaryCards: [
      {
        detail: latest
          ? latest.isFinal
            ? "Disahkan Prof. Hendra Wijaya · 12 Des 2026"
            : `Terakhir diperbarui ${latest.dateLabel}`
          : "Belum ada versi tersimpan",
        key: "latest",
        label: "Versi Terakhir",
        tone: "success",
        value: latest
          ? `${latest.version} · ${latest.isFinal ? "Final" : latest.statusLabel}`
          : "—",
      },
      {
        detail: monitoringDetailLabel(monitoring),
        key: "monitoring",
        label: "Pemantauan Pustaka",
        tone: monitoring.activeJobs > 0 ? "success" : "neutral",
        value: monitoringSummaryLabel(monitoring),
      },
      {
        detail: retention.detail,
        key: "retention",
        label: "Masa Simpan Data",
        tone: retention.daysLeft !== null && retention.daysLeft > 0 ? "neutral" : "error",
        value: retention.label,
      },
    ],
    title: DEMO_PROJECT.title,
    versions,
  };
}

/** Daftar berkas yang ikut terhapus pada modal konfirmasi. */
export function demoDeleteChecklist(scenario: HistoryScenario): string[] {
  const data = demoHistoryData(scenario);
  return deleteChecklist({
    referenceCount: scenario === "kosong" ? 0 : 15,
    versions: data.versions.map((version) => version.version),
  });
}
