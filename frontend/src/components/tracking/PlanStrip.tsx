import type { PlanStep, ToolMeta } from "@/lib/api/types";
import { PLAN_STATUS_LABELS } from "@/lib/tracking/labels";
import { staggerStyle } from "@/lib/motion";
import type { RunProgress, TraceEntry } from "@/lib/tracking/reducer";
import {
  etaProgressLabel,
  referencesProgressLabel,
  stageNote,
  summarizePlan,
} from "@/lib/tracking/stages";

import { PlanStepIcon } from "./PlanStepIcon";

interface PlanStripProps {
  plan: PlanStep[];
  trace: TraceEntry[];
  tools: ToolMeta[];
  progress: RunProgress;
  penggugurOpen: number;
  catatanOpen: number;
}

export function PlanStrip({
  plan,
  trace,
  tools,
  progress,
  penggugurOpen,
  catatanOpen,
}: PlanStripProps) {
  const summary = summarizePlan(plan);
  const eta = etaProgressLabel(progress);
  const references = referencesProgressLabel(progress);
  const issueTotal = penggugurOpen + catatanOpen;

  return (
    <section
      aria-label="Langkah pemeriksaan agen"
      className="card-surface p-gutter-md sm:p-gutter-lg"
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-baseline sm:justify-between">
        <h2 className="text-title-md">
          Langkah Pemeriksaan Agen{" "}
          <span className="font-normal text-on-surface-variant">
            {summary.done} dari {summary.total} selesai
          </span>
        </h2>
        {issueTotal > 0 ? (
          <p className="text-label-md tabular-nums text-on-surface-variant">
            <span className="text-error">{penggugurOpen} wajib diperbaiki</span>
            <span aria-hidden="true"> · </span>
            <span>{catatanOpen} saran</span>
          </p>
        ) : null}
      </div>

      {plan.length === 0 ? (
        <p className="mt-gutter-md text-body-md text-on-surface-variant">
          Rencana kerja belum diterima dari agen.
        </p>
      ) : (
        <ol className="mt-gutter-md grid grid-cols-1 gap-gutter-sm sm:grid-cols-2 lg:grid-cols-5">
          {plan.map((step, index) => (
            <li
              aria-label={`Langkah ${step.step}: ${step.label} — ${PLAN_STATUS_LABELS[step.status]}`}
              className={`flex min-w-0 items-start gap-2 rounded-sm border border-outline-variant bg-surface-container-low px-3 py-2.5 ${
                step.status === "running"
                  ? "animate-fade-in-up-pulse"
                  : "animate-fade-in-up"
              }`}
              key={step.step}
              style={staggerStyle(index)}
            >
              <PlanStepIcon
                className="mt-0.5 size-4 shrink-0"
                status={step.status}
              />
              <div className="min-w-0">
                <p className="line-clamp-2 text-label-lg">
                  {step.step}. {step.label}
                </p>
                <p className="line-clamp-2 text-body-sm text-on-surface-variant">
                  {stageNote(step, trace, tools)}
                </p>
              </div>
            </li>
          ))}
        </ol>
      )}

      {eta || references ? (
        <div className="mt-gutter-md flex flex-col gap-1 border-t border-outline-variant pt-gutter-sm text-body-sm text-on-surface-variant sm:flex-row sm:items-center sm:justify-between">
          <p className="tabular-nums">
            {[eta, references].filter(Boolean).join(" · ")}
          </p>
          <p className="font-mono text-mono-sm">
            Rantai pustaka: Crossref → OpenAlex → DOAJ
          </p>
        </div>
      ) : null}
    </section>
  );
}
