import {
  IconDocument,
  IconDownload,
  IconShield,
} from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { HistorySummary } from "@/lib/history/summary";

interface HistoryHeaderProps {
  projectTitle: string;
  schemeName: string;
  summary: HistorySummary;
  pending: string | null;
  onDownloadPdf: () => void;
  onDownloadRevision: () => void;
}

export function HistoryHeader({
  projectTitle,
  schemeName,
  summary,
  pending,
  onDownloadPdf,
  onDownloadRevision,
}: HistoryHeaderProps) {
  const version = summary.finalRun?.version_label ?? "Belum ada";
  const canDownloadPdf = summary.reportArtifact !== null;
  const canDownloadRevision = Boolean(summary.finalRun?.revision_id);

  return (
    <header className="flex flex-col gap-gutter-lg lg:flex-row lg:items-end lg:justify-between">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          {schemeName.trim() ? (
            <span className="text-body-sm text-on-surface-variant">
              {schemeName}
            </span>
          ) : null}
          <StatusBadge tone="success" showDot>
            {version === "Belum ada" ? "Riwayat aktif" : `${version} · Final`}
          </StatusBadge>
        </div>
        <h1 className="mt-2 font-serif text-headline-lg text-on-surface sm:text-display-lg">
          Riwayat Versi & Pemantauan
        </h1>
        <p className="mt-2 max-w-3xl text-body-md text-on-surface-variant">
          {projectTitle} — arsip versi, pemantauan pustaka, dan jejak pemeriksaan.
        </p>
      </div>
      <div className="flex flex-col gap-gutter-sm sm:flex-row">
        <button
          className="inline-flex items-center justify-center gap-2 rounded-full border border-outline bg-surface-container-lowest px-5 py-2 text-label-md text-primary transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-50"
          disabled={!canDownloadPdf || pending !== null}
          onClick={onDownloadPdf}
          type="button"
        >
          <IconDownload className="size-4" />
          {pending === "pdf" ? "Mengunduh…" : "Unduh Lampiran Audit"}
        </button>
        <button
          className="inline-flex items-center justify-center gap-2 rounded-full bg-primary px-5 py-2 text-label-md text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-50"
          disabled={!canDownloadRevision || pending !== null}
          onClick={onDownloadRevision}
          type="button"
        >
          <IconShield className="size-4" />
          {pending === "revision"
            ? "Mengunduh…"
            : `Unduh Berkas ${version === "Belum ada" ? "Terakhir" : `${version} Final`}`}
        </button>
      </div>
    </header>
  );
}

export function HistoryDocumentHint({ filename }: { filename: string | null }) {
  if (!filename) {
    return null;
  }
  return (
    <span className="inline-flex items-center gap-1 font-mono text-mono-sm text-on-surface-variant">
      <IconDocument className="size-3.5" />
      <span className="break-all">{filename}</span>
    </span>
  );
}
