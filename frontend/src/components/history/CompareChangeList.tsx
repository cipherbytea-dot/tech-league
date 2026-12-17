import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { RevisionDiff } from "@/lib/api/types";
import { compareChangeView, compareSummaryText } from "@/lib/history/compare";

import { CompareChangeCard } from "./CompareChangeCard";

interface CompareChangeListProps {
  diff: RevisionDiff;
}

export function CompareChangeList({ diff }: CompareChangeListProps) {
  const baseVersion = diff.base.version_label ?? "v?";
  const outputVersion = diff.output.version_label ?? "v?";
  return (
    <section className="mt-gutter-xl" aria-labelledby="compare-changes-title">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-serif text-headline-md" id="compare-changes-title">
          Perubahan yang Disetujui
        </h2>
        <StatusBadge className="tabular-nums" tone="neutral">
          {compareSummaryText(diff)}
        </StatusBadge>
      </div>
      <div className="mt-gutter-md space-y-gutter-md">
        {diff.changes.map((change, index) => (
          <CompareChangeCard
            baseVersion={baseVersion}
            change={compareChangeView(change, index)}
            key={`${change.finding_id}-${change.element}-${index}`}
            outputVersion={outputVersion}
          />
        ))}
      </div>
    </section>
  );
}
