import type { PlanStep, ToolMeta } from "@/lib/api/types";
import { formatDurationMs } from "@/lib/tracking/format";
import {
  PLAN_STATUS_LABELS,
  PLAN_STATUS_TONES,
} from "@/lib/tracking/labels";
import type { TraceEntry } from "@/lib/tracking/reducer";
import {
  estimateLabel,
  stageDurationMs,
  stageNote,
  summarizePlan,
} from "@/lib/tracking/stages";

import { PlanStepIcon } from "./PlanStepIcon";
import { StatusBadge } from "./StatusBadge";

interface PlanStageListProps {
  plan: PlanStep[];
  trace: TraceEntry[];
  tools: ToolMeta[];
  active: boolean;
}

export function PlanStageList({
  plan,
  trace,
  tools,
  active,
}: PlanStageListProps) {
  const summary = summarizePlan(plan);

  return (
    <section
      aria-labelledby="stages-title"
      className="card-surface overflow-hidden"
    >
      <div className="flex items-baseline justify-between gap-gutter-md border-b border-outline-variant bg-surface-container-low px-gutter-md py-gutter-md sm:px-gutter-lg">
        <h2 className="text-title-lg" id="stages-title">
          Tahapan Pemeriksaan
        </h2>
        <p className="text-label-md text-on-surface-variant">
          {summary.total} tahap berurutan
        </p>
      </div>

      {plan.length === 0 ? (
        active ? (
          <div className="space-y-3 px-gutter-md py-gutter-lg sm:px-gutter-lg">
            <div className="skeleton" style={{ height: 16, width: "40%" }} />
            <div className="skeleton" style={{ height: 16, width: "70%" }} />
            <div className="skeleton" style={{ height: 16, width: "55%" }} />
          </div>
        ) : (
          <p className="px-gutter-md py-gutter-lg text-body-md text-on-surface-variant sm:px-gutter-lg">
            Rencana kerja belum diterima dari agen.
          </p>
        )
      ) : (
        <ol>
          {plan.map((step) => {
            const duration = formatDurationMs(
              stageDurationMs(trace, step.action),
            );
            const estimate = estimateLabel(step.estimated_ms ?? null);
            return (
              <li
                className="flex flex-col gap-2 border-b border-outline-variant px-gutter-md py-gutter-md last:border-b-0 sm:flex-row sm:items-start sm:px-gutter-lg"
                key={step.step}
              >
                <PlanStepIcon
                  className="mt-0.5 size-5 shrink-0"
                  status={step.status}
                />
                <div className="min-w-0 flex-1">
                  <p className="text-title-md">
                    {step.step}. {step.label}
                  </p>
                  <p
                    className={`mt-0.5 text-body-md text-on-surface-variant${
                      step.status === "skipped" ? " italic" : ""
                    }`}
                  >
                    {stageNote(step, trace, tools)}
                  </p>
                  {estimate ? (
                    <p className="mt-0.5 text-label-sm text-on-surface-variant">
                      Perkiraan durasi: ~{estimate}
                    </p>
                  ) : null}
                </div>
                <div className="flex shrink-0 items-center gap-gutter-md sm:flex-col sm:items-end sm:gap-1">
                  <StatusBadge tone={PLAN_STATUS_TONES[step.status]}>
                    {PLAN_STATUS_LABELS[step.status]}
                  </StatusBadge>
                  <span className="font-mono text-mono-sm tabular-nums text-on-surface-variant">
                    {duration}
                  </span>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
