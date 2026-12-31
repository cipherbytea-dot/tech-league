"use client";

import type { ProjectDetail, Run, RunEvent } from "@/lib/api/types";
import type { ChatController } from "@/lib/workspace/chat";
import type {
  WorkspaceScenario,
  WorkspaceTab,
  WorkspaceViewMode,
} from "@/lib/workspace/model";
import { useAuditWorkspace } from "@/lib/workspace/useAuditWorkspace";

import { AuditWorkspaceScreen } from "./AuditWorkspaceScreen";

interface LiveAuditWorkspaceProps {
  chat: ChatController;
  events: RunEvent[];
  initialTab: WorkspaceTab;
  project: ProjectDetail | null;
  projectId: string;
  run: Run | null;
  runId: string | null;
  scenario: WorkspaceScenario;
  view: WorkspaceViewMode;
  onViewChange: (view: WorkspaceViewMode) => void;
}

export function LiveAuditWorkspace({
  chat,
  events,
  initialTab,
  project,
  projectId,
  run,
  runId,
  scenario,
  view,
  onViewChange,
}: LiveAuditWorkspaceProps) {
  const workspace = useAuditWorkspace({
    events,
    initialTab,
    mode: "live",
    project,
    projectId,
    run,
    runId: run?.id ?? runId,
    scenario,
  });

  return (
    <AuditWorkspaceScreen
      chat={chat}
      onViewChange={onViewChange}
      projectId={projectId}
      view={view}
      workspace={workspace}
    />
  );
}
