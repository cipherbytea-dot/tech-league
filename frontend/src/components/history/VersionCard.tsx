import Link from "next/link";

import { IconCompare, IconDownload } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import { historyHref } from "@/lib/history/links";
import type { HistoryScenario, HistoryVersion } from "@/lib/history/model";

interface VersionCardProps {
  version: HistoryVersion;
  projectId: string;
  scenario: HistoryScenario | null;
  onDownloadFinal: () => void;
}

export function VersionCard({
  version,
  projectId,
  scenario,
  onDownloadFinal,
}: VersionCardProps) {
  return (
    <article
      className={`rounded-lg border bg-surface-container-lowest p-gutter-md sm:p-gutter-lg ${
        version.isFinal ? "border-success" : "border-outline-variant"
      }`}
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <h3 className="font-mono text-title-md font-semibold text-on-surface">
            {version.version} · {version.title}
          </h3>
          <StatusBadge
            tone={version.isFinal ? version.statusTone : "neutral"}
          >
            {version.isFinal ? version.statusLabel : version.formatLabel}
          </StatusBadge>
          <span className="font-mono text-mono-sm text-on-surface-variant">
            {version.dateLabel}
          </span>
        </div>
        <div className="flex shrink-0 flex-wrap items-center gap-2">
          {version.isFinal && version.filename ? (
            <button
              className="inline-flex items-center gap-2 rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-1.5 font-mono text-mono-sm text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
              onClick={onDownloadFinal}
              type="button"
            >
              <IconDownload className="size-4" />
              {version.filename}
            </button>
          ) : null}
          {version.compareKey ? (
            <Link
              className="inline-flex items-center gap-2 rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-1.5 font-mono text-mono-sm text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
              href={historyHref(projectId, scenario, {
                compareKey: version.compareKey,
                view: "bandingkan",
              })}
            >
              <IconCompare className="size-4" />
              Bandingkan {version.compareKey.replace("-", " → ")}
            </Link>
          ) : null}
        </div>
      </div>
      <p className="mt-3 text-body-md text-on-surface-variant">
        {version.summary}
      </p>
      {version.footerMeta ? (
        <p className="mt-3 border-t border-outline-variant pt-3 font-mono text-mono-sm text-on-surface-variant">
          {version.footerMeta}
        </p>
      ) : null}
    </article>
  );
}
