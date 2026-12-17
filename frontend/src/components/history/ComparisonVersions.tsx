import type { ComparisonView } from "@/lib/history/model";

interface ComparisonVersionsProps {
  comparison: ComparisonView;
}

export function ComparisonVersions({ comparison }: ComparisonVersionsProps) {
  return (
    <div className="mt-gutter-lg grid gap-gutter-md md:grid-cols-2">
      <section className="card-surface p-gutter-md sm:p-gutter-lg">
        <div className="flex items-start justify-between gap-2">
          <p className="font-mono text-mono-sm uppercase tracking-[0.4px] text-on-surface-variant">
            Versi Asal
          </p>
          <span className="font-mono text-mono-sm text-on-surface-variant">
            {comparison.baseDateLabel}
          </span>
        </div>
        <p className="mt-2 text-title-md font-semibold text-on-surface">
          {comparison.baseTitle}
        </p>
      </section>
      <section className="rounded-lg border border-success bg-surface-container-lowest p-gutter-md sm:p-gutter-lg">
        <div className="flex items-start justify-between gap-2">
          <p className="font-mono text-mono-sm uppercase tracking-[0.4px] text-success">
            Versi Akhir
          </p>
          <span className="font-mono text-mono-sm text-success">
            {comparison.outputDateLabel}
          </span>
        </div>
        <p className="mt-2 text-title-md font-semibold text-on-surface">
          {comparison.outputTitle}
        </p>
      </section>
    </div>
  );
}
