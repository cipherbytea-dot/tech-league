import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { FindingView } from "@/lib/workspace/model";
import {
  findingDetailBadge,
  findingDetailNote,
  findingMetaLabel,
} from "@/lib/workspace/findings";

import {
  FindingEvidenceBoxes,
  hasFindingEvidence,
} from "./FindingEvidenceBoxes";

interface FindingDetailCardProps {
  finding: FindingView;
  isMarked: boolean;
  onOpenRevision: (finding: FindingView) => void;
}

export function FindingDetailCard({
  finding,
  isMarked,
  onOpenRevision,
}: FindingDetailCardProps) {
  const badge = findingDetailBadge(finding);

  return (
    <article className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <StatusBadge showDot tone={badge.tone}>
          {badge.label}
        </StatusBadge>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {findingMetaLabel(finding)}
        </span>
      </div>
      <h2 className="mt-gutter-md font-serif text-headline-md">
        {finding.title}
      </h2>
      {finding.description ? (
        <p className="mt-gutter-sm text-body-md text-on-surface-variant">
          {finding.description}
        </p>
      ) : null}
      {finding.aiNote ? (
        <div className="mt-gutter-sm rounded-sm bg-surface-container-low px-3 py-2">
          <p className="text-label-sm text-on-surface-variant">
            Penjelasan AI
          </p>
          <p className="mt-1 text-body-sm italic text-on-surface-variant">
            {finding.aiNote}
          </p>
        </div>
      ) : null}
      {hasFindingEvidence(finding) ? (
        <FindingEvidenceBoxes finding={finding} />
      ) : null}
      <div className="my-gutter-lg border-t border-outline-variant" />
      <div className="flex flex-col gap-gutter-md sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <p className="text-body-sm text-on-surface-variant">
            {findingDetailNote(finding)}
          </p>
          {isMarked ? (
            <p className="mt-1 text-label-sm text-primary">
              Ditandai untuk revisi di peramban ini
            </p>
          ) : null}
        </div>
        <button
          className="w-full shrink-0 rounded-sm bg-primary px-4 py-2 text-center text-label-md text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container sm:w-auto"
          onClick={() => onOpenRevision(finding)}
          type="button"
        >
          Tandai untuk Revisi
        </button>
      </div>
    </article>
  );
}
