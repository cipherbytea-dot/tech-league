import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { CompareChangeView } from "@/lib/history/compare";

interface CompareChangeCardProps {
  change: CompareChangeView;
  baseVersion: string;
  outputVersion: string;
}

export function CompareChangeCard({
  change,
  baseVersion,
  outputVersion,
}: CompareChangeCardProps) {
  const tone = change.confidence === "pasti" ? "success" : "warning";
  return (
    <article className="card-surface p-gutter-md">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="font-serif text-title-md text-on-surface">
            {change.title}
          </h3>
          <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
            {change.location}
          </p>
        </div>
        <StatusBadge tone={tone}>{change.confidenceLabel}</StatusBadge>
      </div>
      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div className="rounded-md border border-error bg-error-container/50 px-3 py-2">
          <p className="text-label-sm text-error">Lama ({baseVersion})</p>
          <p className="mt-1 break-words font-mono text-mono-md text-on-surface">
            {change.before}
          </p>
        </div>
        <div className="rounded-md border border-success bg-success-container/50 px-3 py-2">
          <p className="text-label-sm text-success">Baru ({outputVersion})</p>
          <p className="mt-1 break-words font-mono text-mono-md text-on-surface">
            {change.after}
          </p>
        </div>
      </div>
    </article>
  );
}
