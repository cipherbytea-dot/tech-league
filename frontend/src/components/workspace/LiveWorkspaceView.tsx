"use client";

import { RunHeaderActions } from "@/components/tracking/RunHeaderActions";
import { RunStatusBadge } from "@/components/tracking/RunStatusBadge";
import { ProjectHeading } from "@/components/workspace/ProjectHeading";
import {
  isActiveRunStatus,
  isTerminalRunStatus,
} from "@/lib/tracking/reducer";
import { useRunTracking } from "@/lib/tracking/useRunTracking";
import type {
  WorkspaceScenario,
  WorkspaceTab,
} from "@/lib/workspace/model";
import { isAuditWorkspaceStatus } from "@/lib/workspace/status";

import { LiveAuditWorkspace } from "./LiveAuditWorkspace";
import { StreamingWorkspaceBody } from "./StreamingWorkspaceBody";

interface LiveWorkspaceViewProps {
  projectId: string;
  runId?: string | null;
  demo: boolean;
  initialTab: WorkspaceTab;
  scenario: WorkspaceScenario;
}

export function LiveWorkspaceView({
  projectId,
  runId,
  demo,
  initialTab,
  scenario,
}: LiveWorkspaceViewProps) {
  const { cancel, project, retry, state, tools } = useRunTracking({
    demo,
    projectId,
    runId,
  });

  const active = isActiveRunStatus(state.status);
  const terminal = isTerminalRunStatus(state.status);
  const auditReady =
    Boolean(state.run) &&
    !state.loading &&
    !state.loadError &&
    isAuditWorkspaceStatus(state.status);

  if (auditReady) {
    return (
      <LiveAuditWorkspace
        events={state.events}
        initialTab={initialTab}
        project={project}
        projectId={projectId}
        run={state.run}
        runId={runId ?? null}
        scenario={scenario}
      />
    );
  }

  return (
    <div className="animate-fade-in-up mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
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
          badge={
            <RunStatusBadge
              status={state.status}
              llmDegraded={state.llmDegraded}
            />
          }
          project={project}
        />
      ) : null}

      <StreamingWorkspaceBody
        active={active}
        onCancel={cancel}
        onRetry={retry}
        state={state}
        tools={tools}
      />
    </div>
  );
}
