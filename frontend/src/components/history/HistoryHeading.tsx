import Link from "next/link";

import { IconDocument, IconDownload } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import { historyHref } from "@/lib/history/links";
import type { HistoryData, HistoryScenario } from "@/lib/history/model";

interface HistoryHeadingProps {
  data: HistoryData;
  projectId: string;
  scenario: HistoryScenario | null;
  downloading: boolean;
  onDownloadFinal: () => void;
}

const RETENTION_CHIP = "text-on-surface-variant";

export function HistoryHeading({
  data,
  projectId,
  scenario,
  downloading,
  onDownloadFinal,
}: HistoryHeadingProps) {
  const hasFinal = data.versions.some((version) => version.isFinal);
  const downloadLabel = hasFinal
    ? `Unduh Berkas ${data.latestVersion} Final`
    : `Unduh Draf ${data.latestVersion}`;

  return (
    <div className="flex flex-col gap-gutter-md border-b border-outline-variant pb-gutter-lg lg:flex-row lg:items-end lg:justify-between">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-body-sm text-on-surface-variant">
            {data.schemeName}
          </p>
          <StatusBadge tone={data.latestChipTone}>{data.latestChipLabel}</StatusBadge>
          <span className={`text-mono-sm ${RETENTION_CHIP}`}>
            {data.retention.savedLabel}
          </span>
        </div>
        <h1 className="mt-gutter-sm font-serif text-display-lg-mobile sm:text-display-lg">
          Riwayat Versi &amp; Pemantauan
        </h1>
        <p className="mt-gutter-sm max-w-[760px] text-body-md text-on-surface-variant">
          {data.subtitle}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Link
          className="inline-flex items-center justify-center gap-2 rounded-full border border-outline-variant px-4 py-2 text-label-lg text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
          href={historyHref(projectId, scenario, { view: "lampiran" })}
        >
          <IconDocument className="size-4" />
          Unduh Lampiran Audit
        </Link>
        {data.finalFilename ? (
          <button
            className="inline-flex items-center justify-center gap-2 rounded-full bg-primary px-4 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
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
