import Link from "next/link";

import { IconArrowLeft, IconDownload } from "@/components/icons";
import { historyHref } from "@/lib/history/links";
import type {
  ComparisonView,
  HistoryData,
  HistoryScenario,
} from "@/lib/history/model";

interface ComparisonHeaderProps {
  data: HistoryData;
  comparison: ComparisonView;
  projectId: string;
  scenario: HistoryScenario | null;
  downloading: boolean;
  onDownloadFinal: () => void;
}

export function ComparisonHeader({
  data,
  comparison,
  projectId,
  scenario,
  downloading,
  onDownloadFinal,
}: ComparisonHeaderProps) {
  const hasFinal = data.versions.some((version) => version.isFinal);
  const downloadLabel = hasFinal
    ? `Unduh Berkas ${data.latestVersion} Final`
    : `Unduh Draf ${data.latestVersion}`;

  return (
    <div className="flex flex-col gap-gutter-md border-b border-outline-variant pb-gutter-lg lg:flex-row lg:items-end lg:justify-between">
      <div className="min-w-0">
        <p className="font-mono text-mono-sm text-on-surface-variant">
          {comparison.baseVersion} → {comparison.outputVersion} · Perbandingan
          Berkas · {comparison.summaryLabel}
        </p>
        <h1 className="mt-1 font-serif text-display-lg-mobile sm:text-display-lg">
          Perbandingan Versi Proposal ({comparison.baseVersion} →{" "}
          {comparison.outputVersion})
        </h1>
        <p className="mt-gutter-sm max-w-[760px] text-body-md text-on-surface-variant">
          {data.title} — rincian perubahan dari {comparison.baseVersion} ke{" "}
          {comparison.outputVersion}.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Link
          className="inline-flex items-center gap-2 rounded-full border border-outline-variant px-4 py-2 text-label-lg text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
          href={historyHref(projectId, scenario)}
        >
          <IconArrowLeft className="size-4" />
          Kembali ke Riwayat
        </Link>
        {data.finalFilename ? (
          <button
            className="inline-flex items-center gap-2 rounded-full bg-primary px-4 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
            disabled={downloading}
            onClick={onDownloadFinal}
            type="button"
          >
            <IconDownload className="size-4" />
            {downloading ? "Menyiapkan..." : downloadLabel}
          </button>
        ) : null}
      </div>
    </div>
  );
}
