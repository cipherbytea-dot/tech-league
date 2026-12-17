import type { RevisionDiff } from "@/lib/api/types";

interface CompareVersionCardsProps {
  diff: RevisionDiff;
}

export function CompareVersionCards({ diff }: CompareVersionCardsProps) {
  return (
    <div className="mt-gutter-xl grid grid-cols-1 gap-gutter-md sm:grid-cols-2">
      <article className="card-surface p-gutter-md">
        <p className="text-label-md text-on-surface-variant">Versi asal</p>
        <h2 className="mt-2 font-serif text-title-lg text-on-surface">
          {diff.base.version_label ?? "v?"}
        </h2>
        <p className="mt-1 break-all font-mono text-mono-sm text-on-surface-variant">
          {diff.base.filename}
        </p>
      </article>
      <article className="card-surface border-success bg-success-container/20 p-gutter-md">
        <p className="text-label-md text-on-surface-variant">Versi akhir</p>
        <h2 className="mt-2 font-serif text-title-lg text-on-surface">
          {diff.output.version_label ?? "v?"}
        </h2>
        <p className="mt-1 break-all font-mono text-mono-sm text-on-surface-variant">
          {diff.output.filename}
        </p>
      </article>
    </div>
  );
}
