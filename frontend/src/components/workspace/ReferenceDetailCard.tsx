import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { StatusTone } from "@/lib/tracking/labels";
import type {
  ReferenceView,
  SourceTraceChip,
} from "@/lib/workspace/model";
import {
  referenceDescription,
  referenceDetailBadge,
  referenceDisplayTitle,
  referenceMetaLabel,
  sourceTraceStateLabel,
} from "@/lib/workspace/references";

import { ReferenceComparisonTable } from "./ReferenceComparisonTable";
import { ReplacementSuggestionCard } from "./ReplacementSuggestionCard";
import { TONE_TEXT } from "./tone";

interface ReferenceDetailCardProps {
  view: ReferenceView;
  chips: SourceTraceChip[];
  attemptsLoading: boolean;
  chosen: boolean;
  onChoose: (referenceId: string) => void;
}

const CHIP_TONE: Record<StatusTone, string> = {
  error: "border-error bg-error-container text-on-error-container",
  neutral: "border-outline-variant bg-surface-container-low text-on-surface-variant",
  primary: "border-primary-container bg-primary-container text-on-primary-container",
  success: "border-success bg-success-container text-on-success-container",
  warning: "border-warning bg-warning-container text-on-warning-container",
};

export function ReferenceDetailCard({
  view,
  chips,
  attemptsLoading,
  chosen,
  onChoose,
}: ReferenceDetailCardProps) {
  const badge = referenceDetailBadge(view.reference);

  return (
    <article className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <StatusBadge showDot tone={badge.tone}>
          {badge.label}
        </StatusBadge>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {referenceMetaLabel(view)}
        </span>
      </div>
      <h2 className="mt-gutter-md font-serif text-headline-md">
        {referenceDisplayTitle(view.reference)}
      </h2>
      <p className="mt-gutter-sm text-body-md text-on-surface-variant">
        {view.description || referenceDescription(view.reference)}
      </p>
      <div className="my-gutter-lg border-t border-outline-variant" />
      <h3 className="text-label-md text-on-surface">
        Jejak Pemeriksaan Sumber Terbuka
      </h3>
      {attemptsLoading ? (
        <p className="mt-gutter-sm text-body-sm text-on-surface-variant">
          Memuat jejak pemeriksaan sumber terbuka...
        </p>
      ) : (
        <ol className="mt-gutter-sm grid gap-gutter-sm sm:grid-cols-3">
          {chips.map((chip) => (
            <li
              className={`flex items-center justify-between gap-2 rounded-sm border px-3 py-2 ${CHIP_TONE[chip.tone]}`}
              key={chip.source}
            >
              <span className="text-label-sm">
                {chip.order}. {chip.label}
              </span>
              <span
                className={`font-mono text-mono-sm ${TONE_TEXT[chip.tone]}`}
              >
                {sourceTraceStateLabel(chip)}
              </span>
            </li>
          ))}
        </ol>
      )}
      <h3 className="mt-gutter-lg text-label-md text-on-surface">
        Perbandingan Data Artikel
      </h3>
      <ReferenceComparisonTable
        heading={view.comparisonHeading}
        rows={view.comparisonRows}
      />
      {view.replacement ? (
        <ReplacementSuggestionCard
          chosen={chosen}
          onChoose={() => onChoose(view.reference.id)}
          replacement={view.replacement}
        />
      ) : null}
    </article>
  );
}
