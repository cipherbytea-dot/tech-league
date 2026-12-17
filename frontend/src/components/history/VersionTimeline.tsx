import { versionNumber } from "@/lib/history/format";
import type { HistoryScenario, HistoryVersion } from "@/lib/history/model";

import { VersionCard } from "./VersionCard";

interface VersionTimelineProps {
  versions: HistoryVersion[];
  projectId: string;
  scenario: HistoryScenario | null;
  onDownloadFinal: () => void;
}

export function VersionTimeline({
  versions,
  projectId,
  scenario,
  onDownloadFinal,
}: VersionTimelineProps) {
  if (versions.length === 0) {
    return (
      <section className="mt-gutter-xl">
        <h2 className="font-serif text-headline-sm">Linimasa Versi Proposal</h2>
        <div className="card-surface mt-gutter-md p-gutter-lg text-body-md text-on-surface-variant">
          Belum ada versi proposal yang tersimpan. Unggah draf pertama untuk
          memulai linimasa pemeriksaan.
        </div>
      </section>
    );
  }
  const first = versions[0];
  const last = versions[versions.length - 1];
  const range = first && last ? `(${first.version} – ${last.version})` : "";
  const descending = versions
    .slice()
    .sort((left, right) => versionNumber(right.version) - versionNumber(left.version));

  return (
    <section className="mt-gutter-xl">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <h2 className="font-serif text-headline-sm">
          Linimasa Versi Proposal {range}
        </h2>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {versions.length} versi tersimpan
        </span>
      </div>
      <div className="mt-gutter-md space-y-gutter-md">
        {descending.map((version) => (
          <VersionCard
            key={version.id}
            onDownloadFinal={onDownloadFinal}
            projectId={projectId}
            scenario={scenario}
            version={version}
          />
        ))}
      </div>
    </section>
  );
}
