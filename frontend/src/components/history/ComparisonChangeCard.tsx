import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { VersionChange } from "@/lib/history/model";

interface ComparisonChangeCardProps {
  change: VersionChange;
}

export function ComparisonChangeCard({ change }: ComparisonChangeCardProps) {
  return (
    <article className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <h3 className="text-title-md font-semibold text-on-surface">
            {change.title}
          </h3>
          <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
            {change.meta}
          </p>
        </div>
        <StatusBadge className="shrink-0 self-start" tone={change.statusTone}>
          {change.statusLabel}
        </StatusBadge>
      </div>
      <div className="mt-gutter-md grid gap-2 md:grid-cols-2">
        <div className="rounded-md border border-error/40 bg-error-container/40 px-3 py-2">
          <p className="font-mono text-mono-sm font-semibold text-error">
            {change.beforeLabel}
          </p>
          <p className="mt-1 font-mono text-mono-sm leading-relaxed text-on-surface">
            {change.beforeText}
          </p>
        </div>
        <div className="rounded-md border border-success/40 bg-success-container/40 px-3 py-2">
          <p className="font-mono text-mono-sm font-semibold text-success">
            {change.afterLabel}
          </p>
          <p className="mt-1 font-mono text-mono-sm leading-relaxed text-on-surface">
            {change.afterText}
          </p>
        </div>
      </div>
    </article>
  );
}
