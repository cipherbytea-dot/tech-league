import type { PlanStep, RunStatus } from "@/lib/api/types";
import { isActiveRunStatus } from "@/lib/tracking/reducer";
import type { RunProgress } from "@/lib/tracking/reducer";
import {
  estimateLabel,
  etaProgressLabel,
  referencesProgressLabel,
  summarizePlan,
  totalEstimatedMs,
} from "@/lib/tracking/stages";

import { AgentActivityLabel } from "./AgentActivityLabel";

interface ProgressPanelProps {
  plan: PlanStep[];
  progress: RunProgress;
  status: RunStatus | null;
}

export function ProgressPanel({
  plan,
  progress,
  status,
}: ProgressPanelProps) {
  const active = isActiveRunStatus(status);
  const summary = summarizePlan(plan);
  const eta = etaProgressLabel(progress);
  const references = referencesProgressLabel(progress);
  const estimate = estimateLabel(totalEstimatedMs(plan));
  const statusLine = [
    eta,
    references,
    estimate ? `Perkiraan total: ~${estimate}` : null,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <section
      aria-labelledby="progress-title"
      className="card-surface p-gutter-md sm:p-gutter-lg"
    >
      <div className="flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between">
        <h2 className="font-serif text-headline-md" id="progress-title">
          Rencana Kerja &amp; Progres Agen
        </h2>
        <p className="text-label-lg tabular-nums">
          Langkah {summary.done} / {summary.total} · {summary.percent}%
        </p>
      </div>
      <div className="mt-1 min-h-[42px] sm:min-h-[24px]">
        {active ? (
          <AgentActivityLabel plan={plan} status={status} />
        ) : (
          <p className="text-body-md text-on-surface-variant">
            Agen menjalankan {summary.total} tahap pemeriksaan sesuai
            permintaan Anda. Berkas diproses terisolasi.
          </p>
        )}
      </div>

      <div
        aria-label={`Progres pemeriksaan ${summary.percent}%`}
        aria-valuemax={100}
        aria-valuemin={0}
        aria-valuenow={summary.percent}
        className="mt-gutter-md h-1.5 w-full overflow-hidden rounded-full bg-surface-container-high"
        role="progressbar"
      >
        <div
          className={`h-full rounded-full bg-primary transition-[width] duration-200 ease-out${
            active ? " progress-active" : ""
          }`}
          style={{ width: `${summary.percent}%` }}
        />
      </div>

      <div className="mt-gutter-md flex flex-col gap-1 text-body-sm text-on-surface-variant sm:flex-row sm:items-center sm:justify-between">
        <p className="tabular-nums">
          {statusLine || "Menunggu perkiraan waktu dan jumlah rujukan dari agen."}
        </p>
        <p className="font-mono text-mono-sm">
          Rantai pustaka: Crossref → OpenAlex → DOAJ
        </p>
      </div>
    </section>
  );
}
