import type { Gate2SummaryRow } from "@/lib/approvals/model";

interface Gate2SummaryBoxProps {
  rows: Gate2SummaryRow[];
}

export function Gate2SummaryBox({ rows }: Gate2SummaryBoxProps) {
  return (
    <div className="rounded-md border border-outline-variant bg-surface-container-low p-4">
      <p className="text-label-md text-on-surface">Ringkasan yang Disahkan</p>
      <dl className="mt-2 space-y-1.5 text-body-sm">
        {rows.map((row) => (
          <div
            className="flex flex-wrap items-baseline justify-between gap-2"
            key={row.label}
          >
            <dt className="text-on-surface-variant">{row.label}</dt>
            <dd className="font-mono text-mono-sm text-primary">{row.value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
