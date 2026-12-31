"use client";

import { useCallback, useMemo, useState } from "react";

import { RunHeaderActions } from "@/components/tracking/RunHeaderActions";
import { RunStatusBadge } from "@/components/tracking/RunStatusBadge";
import { ProjectHeading } from "@/components/workspace/ProjectHeading";
import {
  isActiveRunStatus,
  isTerminalRunStatus,
} from "@/lib/tracking/reducer";
import { useRunTracking } from "@/lib/tracking/useRunTracking";
import {
  buildAgentSteps,
  draftFormatFromProject,
} from "@/lib/workspace/agent";
import { useWorkspaceChat } from "@/lib/workspace/useWorkspaceChat";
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
  const [startedRunId, setStartedRunId] = useState<string | null>(null);
  const activeRunId = startedRunId ?? runId ?? null;
  const { cancel, project, retry, state, tools } = useRunTracking({
    demo,
    projectId,
    runId: activeRunId,
  });

  const active = isActiveRunStatus(state.status);
  const terminal = isTerminalRunStatus(state.status);
  const auditReady =
    Boolean(state.run) &&
    !state.loading &&
    !state.loadError &&
    isAuditWorkspaceStatus(state.status);
  const chatActive = active && !auditReady;
  const steps = useMemo(() => {
    if (!state.run) {
      return [];
    }
    const draft = project?.documents.find(
      (document) => document.kind === "draft",
    );
    return buildAgentSteps(state.run, draftFormatFromProject(draft));
  }, [project, state.run]);

  const onRunStarted = useCallback((startedRunId: string) => {
    setStartedRunId(startedRunId);
  }, []);
  const chat = useWorkspaceChat({
    active: chatActive,
    onRunStarted,
    project,
    projectId,
    run: state.run,
    steps,
    tools,
    trace: state.trace,
  });

  if (auditReady) {
    return (
      <LiveAuditWorkspace
        chat={chat}
        events={state.events}
        initialTab={initialTab}
        project={project}
        projectId={projectId}
        run={state.run}
        runId={state.run?.id ?? activeRunId}
        scenario={scenario}
      />
    );
  }

  return (
    <div className="animate-fade-in-up mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      {project ? (
        <ProjectHeading
          actions={
            state.run ? (
              <RunHeaderActions
                active={active}
                mode="workspace"
                projectId={projectId}
                runId={state.run.id}
                terminal={terminal}
              />
            ) : null
          }
          badge={<RunStatusBadge status={state.status} />}
          project={project}
        />
      ) : null}

      <StreamingWorkspaceBody
        active={active}
        chat={chat}
        onCancel={cancel}
        onRetry={retry}
        state={state}
      />
    </div>
  );
}
