"use client";

import { revisionChangeView, revisionDiffSummaryText, revisionRangeLabel } from "@/lib/approvals/diff";
import { useRevisionDiff } from "@/lib/approvals/useRevisionDiff";

import { RevisionChangeCard } from "./RevisionChangeCard";

interface RevisionDiffPanelProps {
  enabled: boolean;
  projectId: string;
  runId: string | null;
  refreshToken: string;
}

export function RevisionDiffPanel({
  enabled,
  projectId,
  runId,
  refreshToken,
}: RevisionDiffPanelProps) {
  const controller = useRevisionDiff({ enabled, projectId, refreshToken, runId });
  const hasChanges = Boolean(controller.diff && controller.diff.changes.length > 0);

  if (!enabled) {
    return null;
  }

  return (
    <section className="min-w-0">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-serif text-headline-md text-on-surface">
          Perubahan Berkas {controller.diff ? revisionRangeLabel(controller.diff) : ""}
        </h2>
        {controller.diff ? (
          <p className="font-mono text-mono-sm tabular-nums text-on-surface-variant">
            {revisionDiffSummaryText(controller.diff.summary)}
          </p>
        ) : null}
      </div>

      {controller.loading ? (
        <p className="mt-gutter-md card-surface p-gutter-md text-body-sm text-on-surface-variant">
          Memuat perubahan berkas revisi…
        </p>
      ) : null}

      {!controller.loading && controller.error ? (
        <div className="mt-gutter-md card-surface p-gutter-md">
          <p className="text-body-sm text-error">{controller.error}</p>
          <button
            className="mt-2 rounded-sm border border-outline-variant px-3 py-1 text-label-md text-primary"
            onClick={controller.retry}
            type="button"
          >
            Coba lagi
          </button>
        </div>
      ) : null}

      {!controller.loading && !controller.error && !controller.diff ? (
        <p className="mt-gutter-md card-surface p-gutter-md text-body-sm text-on-surface-variant">
          Belum ada berkas revisi. Perubahan tampil setelah Persetujuan Final
          ditulis menjadi versi baru.
        </p>
      ) : null}

      {controller.diff ? (
        <div className="mt-gutter-md space-y-gutter-md">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-body-sm text-on-surface-variant">
              {controller.diff.base.filename} → {controller.diff.output.filename}
            </p>
            {hasChanges ? (
              <button
                className="rounded-full border border-outline-variant px-4 py-1.5 text-label-md text-primary transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:opacity-60"
                disabled={controller.downloading}
                onClick={() => {
                  void controller.download();
                }}
                type="button"
              >
                {controller.downloading ? "Mengunduh…" : "Unduh Berkas Revisi"}
              </button>
            ) : null}
          </div>
          {controller.downloadError ? (
            <p className="text-body-sm text-error">{controller.downloadError}</p>
          ) : null}
          {!hasChanges ? (
            <p className="card-surface p-gutter-md text-body-sm text-on-surface-variant">
              Tidak ada perubahan yang dapat diterapkan pada dokumen; berkas
              revisi tidak tersedia untuk diunduh.
            </p>
          ) : (
            controller.diff.changes.map((change, index) => (
              <RevisionChangeCard
                baseVersion={controller.diff?.base.version_label ?? "lama"}
                change={revisionChangeView(change, index)}
                key={`${change.finding_id}-${change.element}-${index}`}
                outputVersion={controller.diff?.output.version_label ?? "baru"}
              />
            ))
          )}
        </div>
      ) : null}
    </section>
  );
}
