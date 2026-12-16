import { StatusBadge } from "@/components/tracking/StatusBadge";
import {
  confidenceTone,
  type RevisionChangeView,
} from "@/lib/approvals/diff";

interface RevisionChangeCardProps {
  change: RevisionChangeView;
  baseVersion: string;
  outputVersion: string;
}

export function RevisionChangeCard({
  change,
  baseVersion,
  outputVersion,
}: RevisionChangeCardProps) {
  return (
    <article className="card-surface p-gutter-md">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="font-serif text-title-md text-on-surface">
            {change.title}
          </h3>
          {change.location ? (
            <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
              {change.location}
            </p>
          ) : null}
        </div>
        <StatusBadge tone={confidenceTone(change.confidence)}>
          {change.confidenceLabel}
        </StatusBadge>
      </div>

      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <div className="rounded-md border border-error bg-error-container/50 px-3 py-2">
          <p className="text-label-sm text-error">Lama ({baseVersion})</p>
          <p className="mt-1 break-words font-mono text-mono-md text-on-surface">
            {change.before}
          </p>
        </div>
        <div className="rounded-md border border-success bg-success-container/50 px-3 py-2">
          <p className="text-label-sm text-success">
            Baru ({outputVersion})
          </p>
          <p className="mt-1 break-words font-mono text-mono-md text-on-surface">
            {change.after}
          </p>
        </div>
      </div>
    </article>
  );
}
