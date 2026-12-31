"use client";

import { useCallback, useMemo, useState } from "react";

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
  WorkspaceViewMode,
} from "@/lib/workspace/model";
import { isAuditWorkspaceStatus } from "@/lib/workspace/status";

import { LiveAuditWorkspace } from "./LiveAuditWorkspace";
import { LiveStreamingWorkspace } from "./LiveStreamingWorkspace";

interface LiveWorkspaceViewProps {
  projectId: string;
  runId?: string | null;
  demo: boolean;
  initialTab: WorkspaceTab;
  scenario: WorkspaceScenario;
  view: WorkspaceViewMode;
  onViewChange: (view: WorkspaceViewMode) => void;
}

export function LiveWorkspaceView({
  projectId,
  runId,
  demo,
  initialTab,
  scenario,
  view,
  onViewChange,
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
        onViewChange={onViewChange}
        project={project}
        projectId={projectId}
        run={state.run}
        runId={state.run?.id ?? activeRunId}
        scenario={scenario}
        view={view}
      />
    );
  }

  return (
    <LiveStreamingWorkspace
      active={active}
      chat={chat}
      onCancel={cancel}
      onRetry={retry}
      onViewChange={onViewChange}
      project={project}
      projectId={projectId}
      state={state}
      terminal={terminal}
      view={view}
    />
  );
}
