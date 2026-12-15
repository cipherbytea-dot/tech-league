import type {
  MeasurementCard,
  MeasurementSummary,
} from "@/lib/workspace/model";

import { TONE_TEXT } from "./tone";

interface MeasurementSummaryCardProps {
  summary: MeasurementSummary;
}

function cardText(card: MeasurementCard): string {
  if (!card.detail) {
    return card.value;
  }
  return card.detailStyle === "paren"
    ? `${card.value} (${card.detail})`
    : `${card.value} · ${card.detail}`;
}

export function MeasurementSummaryCard({
  summary,
}: MeasurementSummaryCardProps) {
  return (
    <section className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between">
        <h2 className="text-label-md text-on-surface">{summary.title}</h2>
        {summary.pagesLabel ? (
          <span className="font-mono text-mono-sm text-on-surface-variant">
            {summary.pagesLabel}
          </span>
        ) : null}
      </div>
      {summary.available ? (
        <div className="mt-gutter-md grid grid-cols-2 gap-gutter-sm lg:grid-cols-4">
          {summary.cards.map((card) => (
            <div
              className="rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-2"
              key={card.key}
            >
              <p className="text-body-sm text-on-surface-variant">
                {card.label}
              </p>
              <p
                className={`mt-1 font-mono text-mono-md ${TONE_TEXT[card.tone]}`}
              >
                {cardText(card)}
              </p>
            </div>
          ))}
        </div>
      ) : (
        <p className="mt-gutter-sm text-body-sm text-on-surface-variant">
          {summary.note}
        </p>
      )}
    </section>
  );
}
