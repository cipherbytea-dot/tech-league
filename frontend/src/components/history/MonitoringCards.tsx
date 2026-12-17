import { StatusBadge } from "@/components/tracking/StatusBadge";
import { formatDateTimeWib } from "@/lib/history/format";
import type { MonitoringReferenceRow } from "@/lib/history/monitoring";

interface MonitoringCardsProps {
  rows: MonitoringReferenceRow[];
}

export function MonitoringCards({ rows }: MonitoringCardsProps) {
  return (
    <div className="mt-gutter-md grid grid-cols-1 gap-3 md:hidden">
      {rows.map((row) => (
        <article className="card-surface p-gutter-md" key={row.job.reference_id}>
          <p className="break-words text-label-md text-on-surface">{row.title}</p>
          <p className="mt-1 break-all font-mono text-mono-sm text-on-surface-variant">
            {row.doi ?? "Tanpa DOI"}
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <StatusBadge showDot tone={row.statusTone}>
              {row.statusLabel}
            </StatusBadge>
            <span className="text-body-sm text-on-surface-variant">{row.source}</span>
          </div>
          <dl className="mt-3 grid grid-cols-1 gap-1 font-mono text-mono-sm tabular-nums text-on-surface-variant">
            <div>
              <dt className="inline">Diperiksa: </dt>
              <dd className="inline">{formatDateTimeWib(row.job.last_run_at)}</dd>
            </div>
            <div>
              <dt className="inline">Berikutnya: </dt>
              <dd className="inline">{formatDateTimeWib(row.job.next_run_at)}</dd>
            </div>
          </dl>
        </article>
      ))}
    </div>
  );
}
