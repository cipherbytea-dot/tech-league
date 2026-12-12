"use client";

import { LoadStatusNotices } from "@/components/tracking/LoadStatusNotices";
import { PlanStageList } from "@/components/tracking/PlanStageList";
import { PlanStrip } from "@/components/tracking/PlanStrip";
import { ProducerControls } from "@/components/tracking/ProducerControls";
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

interface WorkspaceViewProps {
  projectId: string;
  runId?: string | null;
  demo: boolean;
}

export function WorkspaceView({
  projectId,
  runId,
  demo,
}: WorkspaceViewProps) {
  const { cancel, project, retry, state, tools } = useRunTracking({
    demo,
    projectId,
    runId,
  });

  const runError =
    state.error && state.error.code !== "CANCEL_FAILED" ? state.error : null;
  const cancelError =
    state.error?.code === "CANCEL_FAILED" ? state.error.message : null;
  const active = isActiveRunStatus(state.status);
  const terminal = isTerminalRunStatus(state.status);

  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      {project ? (
        <ProjectHeading
          actions={
            <RunHeaderActions
              active={active}
              mode="workspace"
              projectId={projectId}
              runId={runId}
              terminal={terminal}
            />
          }
          badge={<RunStatusBadge status={state.status} />}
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
                    cancelError={cancelError}
                    onCancel={cancel}
                  />
                ) : null}
              </div>
            </div>
          </>
        ) : null}
      </div>
    </div>
  );
}
