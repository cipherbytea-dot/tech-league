import type { AppendixComplianceCard } from "@/lib/history/model";

interface AppendixComplianceProps {
  cards: AppendixComplianceCard[];
}

const TONE_CLASSES = {
  error: "text-error",
  neutral: "text-on-surface",
  primary: "text-primary",
  success: "text-success",
  warning: "text-warning",
} as const;

export function AppendixCompliance({ cards }: AppendixComplianceProps) {
  return (
    <section className="mt-5">
      <h3 className="font-serif text-title-md font-semibold text-on-surface">
        1. Ringkasan Kepatuhan
      </h3>
      <div className="mt-2 grid gap-2 sm:grid-cols-2">
        {cards.map((card) => (
          <div
            className="rounded-md border border-outline-variant px-3 py-2"
            key={card.label}
          >
            <p className="font-mono text-mono-sm text-on-surface-variant">
              {card.label}
            </p>
            <p className={`mt-1 font-mono text-mono-sm ${TONE_CLASSES[card.tone]}`}>
              {card.value}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
