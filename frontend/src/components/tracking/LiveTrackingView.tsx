"use client";

import { LoadStatusNotices } from "@/components/tracking/LoadStatusNotices";
import { PlanStageList } from "@/components/tracking/PlanStageList";
import { ProducerControls } from "@/components/tracking/ProducerControls";
import { ProgressPanel } from "@/components/tracking/ProgressPanel";
import { RunErrorNotice } from "@/components/tracking/RunErrorNotice";
import { RunHeaderActions } from "@/components/tracking/RunHeaderActions";
import { RunStatusBadge } from "@/components/tracking/RunStatusBadge";
import { TraceLog } from "@/components/tracking/TraceLog";
import { ProjectHeading } from "@/components/workspace/ProjectHeading";
import {
  isActiveRunStatus,
  isTerminalRunStatus,
} from "@/lib/tracking/reducer";
import { useRunTracking } from "@/lib/tracking/useRunTracking";

interface LiveTrackingViewProps {
  projectId: string;
  runId?: string | null;
  demo: boolean;
}

export function LiveTrackingView({
  projectId,
  runId,
  demo,
}: LiveTrackingViewProps) {
  const { cancel, project, retry, state, tools } = useRunTracking({
    demo,
    projectId,
    runId,
  });

  const runError =
    state.error && state.error.code !== "CANCEL_FAILED" ? state.error : null;
  const cancelError =
    state.error?.code === "CANCEL_FAILED" ? state.error.message : null;
  const terminal = isTerminalRunStatus(state.status);
  const active = isActiveRunStatus(state.status);

  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      {project ? (
        <ProjectHeading
          actions={
            <RunHeaderActions
              active={active}
              mode="tracking"
              projectId={projectId}
              runId={runId}
              terminal={terminal}
            />
          }
          badge={
            <RunStatusBadge
              status={state.status}
              llmDegraded={state.llmDegraded}
            />
          }
          project={project}
        />
      ) : null}

      <div className="mt-gutter-xl space-y-gutter-lg">
        <LoadStatusNotices
          hasRun={Boolean(state.run)}
          loadError={state.loadError}
          loading={state.loading}
          onRetry={retry}
        />

        {runError ? (
          <RunErrorNotice error={runError} onRetry={retry} />
        ) : null}

        {state.run && !state.loading && !state.loadError ? (
          <>
            <ProgressPanel
              plan={state.plan}
              progress={state.progress}
              status={state.status}
            />

            <div className="grid gap-gutter-lg lg:grid-cols-12">
              <div className="lg:col-span-7">
                <PlanStageList
                  active={active}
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
                    cancelError={cancelError}
                    onCancel={cancel}
                  />
                ) : null}
              </div>
            </div>

            {terminal ? (
              <p className="text-body-sm text-on-surface-variant">
                Pemeriksaan sudah berakhir. Jejak ini tersimpan untuk riwayat
                dan dapat dibuka kembali dari Ruang Kerja.
              </p>
            ) : null}
          </>
        ) : null}
      </div>
    </div>
  );
}
