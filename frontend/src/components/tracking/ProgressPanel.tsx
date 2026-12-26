import type { PlanStep } from "@/lib/api/types";
import type { RunProgress } from "@/lib/tracking/reducer";
import {
  etaProgressLabel,
  referencesProgressLabel,
  summarizePlan,
} from "@/lib/tracking/stages";

interface ProgressPanelProps {
  plan: PlanStep[];
  progress: RunProgress;
}

export function ProgressPanel({ plan, progress }: ProgressPanelProps) {
  const summary = summarizePlan(plan);
  const eta = etaProgressLabel(progress);
  const references = referencesProgressLabel(progress);

  return (
    <section
      aria-labelledby="progress-title"
      className="card-surface p-gutter-md sm:p-gutter-lg"
    >
      <div className="flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between">
        <h2 className="font-serif text-headline-md" id="progress-title">
          Rencana Kerja &amp; Progres Agen
        </h2>
        <p
          className="animate-fade-in text-label-lg tabular-nums"
          key={`${summary.done}-${summary.percent}`}
        >
          Langkah {summary.done} / {summary.total} · {summary.percent}%
        </p>
      </div>
      <p className="mt-1 text-body-md text-on-surface-variant">
        Agen menjalankan {summary.total} tahap pemeriksaan sesuai permintaan
        Anda. Berkas diproses terisolasi.
      </p>

      <div
        aria-label={`Progres pemeriksaan ${summary.percent}%`}
        aria-valuemax={100}
        aria-valuemin={0}
        aria-valuenow={summary.percent}
        className="mt-gutter-md h-1.5 w-full overflow-hidden rounded-full bg-surface-container-high"
        role="progressbar"
      >
        <div
          className="animate-progress-sweep h-full rounded-full transition-[width] duration-[400ms] ease-out"
          style={{ width: `${summary.percent}%` }}
        />
      </div>

      <div className="mt-gutter-md flex flex-col gap-1 text-body-sm text-on-surface-variant sm:flex-row sm:items-center sm:justify-between">
        <p className="tabular-nums">
          {[eta, references].filter(Boolean).join(" · ") ||
            "Menunggu perkiraan waktu dan jumlah rujukan dari agen."}
        </p>
        <p className="font-mono text-mono-sm">
          Rantai pustaka: Crossref → OpenAlex → DOAJ
        </p>
      </div>
    </section>
  );
}
