import { IconCheckCircle, IconRefresh, IconShield } from "@/components/icons";
import type { HistorySummaryCard } from "@/lib/history/model";

interface SummaryCardsProps {
  cards: HistorySummaryCard[];
}

const CARD_ICONS = {
  latest: IconCheckCircle,
  monitoring: IconRefresh,
  retention: IconShield,
} as const;

const CARD_VALUE_CLASSES = {
  latest: "text-on-surface",
  monitoring: "text-success",
  retention: "text-on-surface",
} as const;

export function SummaryCards({ cards }: SummaryCardsProps) {
  return (
    <div className="mt-gutter-lg grid gap-gutter-md md:grid-cols-3">
      {cards.map((card) => {
        const Icon = CARD_ICONS[card.key];
        const accent =
          card.key === "monitoring" && card.tone !== "success"
            ? "text-on-surface-variant"
            : card.key === "monitoring"
              ? "text-success"
              : "text-success";
        return (
          <section className="card-surface p-gutter-md sm:p-gutter-lg" key={card.key}>
            <div className="flex items-start justify-between gap-2">
              <p className="font-mono text-mono-sm uppercase tracking-[0.4px] text-on-surface-variant">
                {card.label}
              </p>
              <Icon className={`size-4 shrink-0 ${accent}`} />
            </div>
            <p
              className={`mt-2 font-mono text-headline-sm font-bold tabular-nums ${
                card.key === "monitoring" && card.tone !== "success"
                  ? "text-on-surface-variant"
                  : CARD_VALUE_CLASSES[card.key]
              }`}
            >
              {card.value}
            </p>
            <p className="mt-1 text-body-sm text-on-surface-variant">
              {card.detail}
            </p>
          </section>
        );
      })}
    </div>
  );
}
