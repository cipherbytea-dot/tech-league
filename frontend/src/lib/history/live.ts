import type {
  ArtifactSummary,
  AuditEntry,
  AuthUser,
  DocumentSummary,
  MonitoringResponse,
  ProjectDetail,
  ProjectRunTimelineItem,
  Reference,
  RevisionDiff,
  RevisionSummary,
} from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";

import { auditEntryViews } from "./audit";
import { comparisonFromDiff } from "./compare";
import {
  formatWibDate,
  formatWibDateTime,
  retentionFrom,
} from "./format";
import {
  APPENDIX_DISCLAIMER,
  type ComparisonView,
  type HistoryData,
  type HistoryVersion,
} from "./model";
import { buildMonitoringView, monitoringDetailLabel, monitoringSummaryLabel } from "./monitoring";
import {
  compareOptionsFor,
  compareKeyFor,
  comparisonFromMissingCodes,
} from "./versions";

export interface LiveHistoryInput {
  project: ProjectDetail;
  runs: ProjectRunTimelineItem[];
  monitoring: MonitoringResponse | null;
  monitoringUnavailable: boolean;
  references: Reference[];
  user: AuthUser;
  audit: AuditEntry[] | null;
  auditUnavailable: boolean;
  revisions: RevisionSummary[] | null;
  diffs: Record<string, RevisionDiff>;
  artifacts: ArtifactSummary[] | null;
  now: string;
}

function draftDocuments(project: ProjectDetail): DocumentSummary[] {
  return project.documents
    .filter((document) => document.kind === "draft")
    .slice()
    .sort((left, right) => left.created_at.localeCompare(right.created_at));
}

function documentForVersion(
  version: string,
  index: number,
  drafts: DocumentSummary[],
): DocumentSummary | null {
  const byLabel = drafts.find(
    (document) => (document.version_label ?? "").toLowerCase() === version,
  );
  return byLabel ?? drafts[index] ?? null;
}

function formatOf(document: DocumentSummary | null): {
  label: string;
  short: string;
} {
  if (!document) {
    return { label: "Format belum diketahui", short: "Dokumen" };
  }
  const pdf = document.original_filename.toLowerCase().endsWith(".pdf");
  return pdf
    ? { label: "PDF · Perkiraan", short: "PDF" }
    : { label: "Word · Pasti", short: "Word" };
}

function statusOf(
  run: ProjectRunTimelineItem,
  isFinal: boolean,
): {
  label: string;
  tone: StatusTone;
  final: boolean;
} {
  switch (run.status) {
    case "completed":
      return isFinal
        ? { final: true, label: "Final", tone: "success" }
        : { final: false, label: "Selesai", tone: "success" };
    case "failed":
      return { final: false, label: "Gagal", tone: "error" };
    case "cancelled":
      return { final: false, label: "Dibatalkan", tone: "neutral" };
    case "rejected":
      return { final: false, label: "Ditolak", tone: "error" };
    case "awaiting_gate1":
    case "awaiting_gate2":
      return { final: false, label: "Menunggu Persetujuan", tone: "warning" };
    case "running":
      return { final: false, label: "Sedang Diperiksa", tone: "primary" };
    default:
      return { final: false, label: "Mengantre", tone: "neutral" };
  }
}

function versionTitle(
  run: ProjectRunTimelineItem,
  index: number,
  formatShort: string,
  isFinal: boolean,
): string {
  if (isFinal) {
    return "Berkas Final Disahkan";
  }
  if (index === 0 && formatShort === "PDF") {
    return "Unggahan Awal PDF";
  }
  if (index === 0) {
    return "Unggahan Awal Draf";
  }
  return `Pemeriksaan Draf ${formatShort}`;
}

function versionSummary(run: ProjectRunTimelineItem): string {
  const fixed = run.fixed_codes?.length ?? 0;
  const open = run.penggugur_open + run.catatan_open;
  const parts: string[] = [];
  if (fixed > 0) {
    parts.push(`${fixed} kode temuan sudah hilang`);
  }
  if (open > 0) {
    parts.push(
      `${run.penggugur_open} penggugur dan ${run.catatan_open} catatan masih terbuka`,
    );
  }
  if (parts.length === 0) {
    return run.status === "completed"
      ? "Tidak ada temuan terbuka pada pemeriksaan ini."
      : "Belum ada ringkasan temuan dari server.";
  }
  return `${parts.join("; ")}.`;
}

/** Menyusun linimasa versi dari run nyata; nomor versi mengikuti urutan waktu. */
export function liveVersions(
  collection: ProjectRunTimelineItem[],
  project: ProjectDetail,
): HistoryVersion[] {
  const sorted = collection
    .slice()
    .sort((left, right) => left.created_at.localeCompare(right.created_at));
  const drafts = draftDocuments(project);
  return sorted.map((run, index) => {
    const version = `v${index + 1}`;
    const document = documentForVersion(version, index, drafts);
    const format = formatOf(document);
    const isLatest = index === sorted.length - 1;
    const isFinal =
      isLatest && run.status === "completed" && project.status === "submitted";
    const status = statusOf(run, isFinal);
    const isBeforeLatest = index === sorted.length - 2;
    return {
      compareKey: isBeforeLatest ? compareKeyFor(version, `v${index + 2}`) : null,
      createdAt: run.created_at,
      dateLabel: formatWibDateTime(run.created_at),
      documentId: document?.id ?? null,
      filename: document?.original_filename ?? null,
      findingCodes: run.finding_codes ?? [],
      fixedCodes: run.fixed_codes ?? [],
      footerMeta: isFinal
        ? `Diperiksa agen Telisik · ${formatWibDateTime(run.created_at)}`
        : null,
      formatLabel: format.label,
      id: run.id,
      isFinal: status.final,
      statusLabel: status.label,
      statusTone: status.tone,
      summary: versionSummary(run),
      title: versionTitle(run, index, format.short, isFinal),
      version,
    };
  });
}

function buildComparison(
  base: HistoryVersion,
  output: HistoryVersion,
  run: ProjectRunTimelineItem | undefined,
  revisions: RevisionSummary[] | null,
  diffs: Record<string, RevisionDiff>,
): ComparisonView {
  const fallback = comparisonFromMissingCodes(base, output);
  if (!run || !revisions || revisions.length === 0) {
    return fallback;
  }
  const revision = revisions.find((item) => item.run_id === run.id);
  const diff = revision ? diffs[revision.id] : undefined;
  if (!diff) {
    return fallback;
  }
  const fromDiff = comparisonFromDiff(diff);
  return {
    ...fromDiff,
    baseDateLabel: base.dateLabel,
    baseTitle: `${base.version} · ${base.title}`,
    baseVersion: base.version,
    key: compareKeyFor(base.version, output.version),
    outputDateLabel: output.dateLabel,
    outputTitle: `${output.version} · ${output.title}`,
    outputVersion: output.version,
  };
}

function referenceCounts(references: Reference[]): string {
  if (references.length === 0) {
    return "Belum ada daftar pustaka dari server";
  }
  const verified = references.filter((item) => item.status === "verified").length;
  const review = references.filter((item) => item.status === "review").length;
  const problem = references.filter((item) => item.status === "problem").length;
  return `${verified} Terverifikasi · ${review} Ditinjau · ${problem} Ditarik`;
}

function latestDraft(drafts: DocumentSummary[]): DocumentSummary | null {
  return drafts[drafts.length - 1] ?? null;
}

function finalArtifact(artifacts: ArtifactSummary[] | null): ArtifactSummary | null {
  if (!artifacts || artifacts.length === 0) {
    return null;
  }
  const sorted = artifacts
    .slice()
    .sort((left, right) => right.created_at.localeCompare(left.created_at));
  return (
    sorted.find(
      (artifact) =>
        artifact.kind === "revision_docx" || artifact.kind === "package_zip",
    ) ?? sorted[0] ?? null
  );
}

/** Menyusun layar Riwayat dari data server yang tersedia tanpa mengarang isi. */
export function buildLiveHistoryData(input: LiveHistoryInput): HistoryData {
  const {
    project,
    runs,
    monitoring,
    monitoringUnavailable,
    references,
    user,
    audit,
    auditUnavailable,
    revisions,
    diffs,
    artifacts,
    now,
  } = input;
  const versions = liveVersions(runs, project);
  const sortedRuns = runs
    .slice()
    .sort((left, right) => left.created_at.localeCompare(right.created_at));
  const comparisons: Record<string, ComparisonView> = {};
  for (let index = 1; index < versions.length; index += 1) {
    const base = versions[index - 1];
    const output = versions[index];
    if (!base || !output) {
      continue;
    }
    const key = compareKeyFor(base.version, output.version);
    comparisons[key] = buildComparison(
      base,
      output,
      sortedRuns[index],
      revisions,
      diffs,
    );
  }
  const latest = versions[versions.length - 1] ?? null;
  const drafts = draftDocuments(project);
  const displayDoc = latestDraft(drafts);
  const finalDoc = latest?.isFinal ? displayDoc : null;
  const artifact = finalArtifact(artifacts);
  const monitoringView = buildMonitoringView({
    canRunNow: user.role === "pengusul",
    references,
    response: monitoring,
    submitted: project.status === "submitted",
    unavailable: monitoringUnavailable,
  });
  const auditViews = auditEntryViews(audit ?? []);
  const retention = retentionFrom(
    project.retention_expires_at,
    project.data_consent_at,
    now,
  );
  const endorsement = project.documents.find(
    (document) => document.kind === "endorsement",
  );
  const reviewName = project.reviewer?.full_name ?? "Peninjau";
  const pengusulName = user.role === "pengusul" ? user.full_name : "Pengusul";
  const latestComparisonKey =
    latest && versions.length > 1
      ? compareKeyFor(versions[versions.length - 2]?.version ?? "v1", latest.version)
      : null;
  const latestComparison = latestComparisonKey
    ? comparisons[latestComparisonKey] ?? null
    : null;
  const finalFilename = latest?.isFinal
    ? finalDoc?.original_filename ??
      (artifact ? `Berkas_${artifact.kind}.bin` : null)
    : null;

  return {
    appendix: {
      artifactId: artifact?.id ?? null,
      changes: (latestComparison?.changes ?? []).map((change) => ({
        after: change.afterText,
        before: change.beforeText,
        label: change.title.replace(/^\d+\.\s*/, ""),
      })),
      complianceCards: [
        {
          label: "Format & Ukuran Halaman",
          tone: displayDoc?.page_count ? "success" : "neutral",
          value: displayDoc
            ? `${displayDoc.original_filename} · ${displayDoc.page_count ?? "?"} hal.`
            : "Belum ada dokumen draf dari server.",
        },
        {
          label: "Batas Anggaran (RAB)",
          tone: "neutral",
          value: "Ringkasan anggaran belum tersedia dari server.",
        },
        {
          label: "Status Daftar Pustaka",
          tone: references.some((item) => item.status === "problem")
            ? "error"
            : references.some((item) => item.status === "review")
              ? "warning"
              : references.length > 0
                ? "success"
                : "neutral",
          value: referenceCounts(references),
        },
        {
          label: "Halaman Pengesahan",
          tone: endorsement ? "success" : "warning",
          value: endorsement
            ? `Terlampir (${endorsement.original_filename})`
            : "Belum dilampirkan.",
        },
      ],
      disclaimer: APPENDIX_DISCLAIMER,
      filename: "Lampiran_Riwayat_Audit.pdf",
      generatedLabel: formatWibDateTime(now),
      id: `TLSK-${project.scheme_code || "PRJ"}-${project.id.slice(0, 6).toUpperCase()}`,
      peninjauName: reviewName,
      pengusulName,
      projectTitle: project.title,
      schemeName: project.scheme_name,
      signatures: [
        {
          dateLabel: finalDoc ? formatWibDateTime(finalDoc.created_at) : "—",
          name: pengusulName,
          role: "Disetujui Pengusul",
        },
        {
          dateLabel: latest ? latest.dateLabel : "—",
          name: reviewName,
          role: "Disahkan Peninjau",
        },
      ],
      statusLabel: latest
        ? `${latest.version} ${latest.isFinal ? "Final Disahkan" : latest.statusLabel}`
        : "Belum ada versi",
      statusTone: latest?.isFinal ? "success" : "neutral",
    },
    audit: auditViews,
    auditNotice: auditUnavailable
      ? "Endpoint jejak audit belum tersedia di server; aktivitas tidak dapat dimuat."
      : auditViews.length === 0
        ? "Belum ada aktivitas tercatat untuk proyek ini."
        : null,
    canManage: user.role === "pengusul",
    compareOptions: compareOptionsFor(versions),
    comparisons,
    deleted: false,
    finalArtifactId: artifact?.id ?? null,
    finalDocumentId: finalDoc?.id ?? null,
    finalFilename,
    latestChipLabel: latest
      ? `${latest.version} · ${latest.isFinal ? "Final Disahkan" : latest.statusLabel}`
      : "Belum ada versi",
    latestChipTone: latest?.isFinal ? "success" : "neutral",
    latestDetail: latest
      ? latest.isFinal
        ? `Disahkan ${reviewName} · ${formatWibDate(latest.createdAt)}`
        : `Terakhir diperbarui ${latest.dateLabel}`
      : "Unggah draf pertama untuk memulai riwayat.",
    latestVersion: latest?.version ?? "—",
    monitoring: monitoringView,
    notices: [],
    projectId: project.id,
    retention,
    schemeName: project.scheme_name,
    subtitle: `${project.title} — arsip versi, pantauan status daftar pustaka setelah dikirim, dan jejak pemeriksaan.`,
    summaryCards: [
      {
        detail: latest
          ? latest.isFinal
            ? `Disahkan ${reviewName} · ${formatWibDate(latest.createdAt)}`
            : `Terakhir diperbarui ${latest.dateLabel}`
          : "Belum ada versi tersimpan",
        key: "latest",
        label: "Versi Terakhir",
        tone: latest?.isFinal ? "success" : "neutral",
        value: latest
          ? `${latest.version} · ${latest.isFinal ? "Final" : latest.statusLabel}`
          : "—",
      },
      {
        detail: monitoringDetailLabel(monitoringView),
        key: "monitoring",
        label: "Pemantauan Pustaka",
        tone: monitoringView.activeJobs > 0 ? "success" : "neutral",
        value: monitoringSummaryLabel(monitoringView),
      },
      {
        detail: retention.detail,
        key: "retention",
        label: "Masa Simpan Data",
        tone: retention.daysLeft !== null && retention.daysLeft > 0 ? "neutral" : "error",
        value: retention.label,
      },
    ],
    title: project.title,
    versions,
  };
}
