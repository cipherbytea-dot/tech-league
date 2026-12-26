import { LoadStatusNotices } from "@/components/tracking/LoadStatusNotices";
import { PlanStageList } from "@/components/tracking/PlanStageList";
import { PlanStrip } from "@/components/tracking/PlanStrip";
import { ProducerControls } from "@/components/tracking/ProducerControls";
import { RunErrorNotice } from "@/components/tracking/RunErrorNotice";
import { TraceLog } from "@/components/tracking/TraceLog";
import type { ToolMeta } from "@/lib/api/types";
import type { TrackingState } from "@/lib/tracking/reducer";

interface StreamingWorkspaceBodyProps {
  state: TrackingState;
  tools: ToolMeta[];
  active: boolean;
  onCancel: () => Promise<void>;
  onRetry: () => void;
}

export function StreamingWorkspaceBody({
  state,
  tools,
  active,
  onCancel,
  onRetry,
}: StreamingWorkspaceBodyProps) {
  const runError =
    state.error && state.error.code !== "CANCEL_FAILED" ? state.error : null;
  const cancelError =
    state.error?.code === "CANCEL_FAILED" ? state.error.message : null;

  return (
    <div className="mt-gutter-xl space-y-gutter-lg">
      <LoadStatusNotices
        hasRun={Boolean(state.run)}
        loadError={state.loadError}
        loading={state.loading}
        onRetry={onRetry}
      />

      {runError ? <RunErrorNotice error={runError} onRetry={onRetry} /> : null}

      {state.run && !state.loading && !state.loadError ? (
        <>
          <PlanStrip
            catatanOpen={state.run.catatan_open}
            penggugurOpen={state.run.penggugur_open}
            plan={state.plan}
            progress={state.progress}
            tools={tools}
            trace={state.trace}
          />

          <div className="grid gap-gutter-lg lg:grid-cols-12">
            <div className="lg:col-span-7">
              <PlanStageList
                plan={state.plan}
                tools={tools}
                trace={state.trace}
              />
            </div>
            <div className="space-y-gutter-lg lg:col-span-5">
              <TraceLog
                connection={state.connection}
                tools={tools}
                trace={state.trace}
              />
              {active ? (
                <ProducerControls
                  awaitingApproval={state.status === "awaiting_approval"}
                  cancelError={cancelError}
                  onCancel={onCancel}
                />
              ) : null}
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
