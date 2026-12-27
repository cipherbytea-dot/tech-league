import { PlanStepIcon } from "@/components/tracking/PlanStepIcon";
import type {
  TriageSummary,
  WorkspaceAgentStep,
} from "@/lib/workspace/model";

interface AgentStepStripProps {
  steps: WorkspaceAgentStep[];
  triage: TriageSummary;
}

function stepCardClass(status: WorkspaceAgentStep["status"]): string {
  if (status === "running") {
    return "border-primary bg-surface-container-lowest";
  }
  return "border-outline-variant bg-surface-container-low";
}

export function AgentStepStrip({ steps, triage }: AgentStepStripProps) {
  const doneCount = steps.filter((step) => step.status === "done").length;

  return (
    <section
      aria-label="Langkah pemeriksaan agen"
      className="rounded-md border border-outline-variant bg-surface-container-lowest p-gutter-md"
    >
      <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-label-md text-on-surface">
          Langkah Pemeriksaan Agen{" "}
          <span className="font-normal text-on-surface-variant">
            {doneCount} dari {steps.length} selesai
          </span>
        </p>
        <p className="font-mono text-mono-sm text-error">
          {triage.penggugur} wajib diperbaiki · {triage.catatan} saran
        </p>
      </div>
      <ol className="mt-gutter-md grid gap-gutter-sm sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        {steps.map((step) => (
          <li
            className={`flex items-start gap-2 rounded-md border px-3 py-2 ${stepCardClass(step.status)}`}
            key={step.step}
          >
            <PlanStepIcon
              className="mt-0.5 size-5 shrink-0"
              status={step.status}
            />
            <span className="min-w-0">
              <span className="block text-label-sm text-on-surface">
                {step.step}. {step.label}
              </span>
              <span className="mt-1 block text-body-sm text-on-surface-variant">
                {step.note}
              </span>
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}
