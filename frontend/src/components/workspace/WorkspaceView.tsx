"use client";

import type {
  WorkspaceScenario,
  WorkspaceTab,
} from "@/lib/workspace/model";

import { DemoAuditWorkspace } from "./DemoAuditWorkspace";
import { LiveWorkspaceView } from "./LiveWorkspaceView";

interface WorkspaceViewProps {
  projectId: string;
  runId?: string | null;
  demo: boolean;
  initialTab: WorkspaceTab;
  scenario: WorkspaceScenario;
}

export function WorkspaceView({
  projectId,
  runId,
  demo,
  initialTab,
  scenario,
}: WorkspaceViewProps) {
  if (demo) {
    return (
      <DemoAuditWorkspace
        initialTab={initialTab}
        projectId={projectId}
        scenario={scenario}
      />
    );
  }

  return (
    <LiveWorkspaceView
      demo={false}
      initialTab={initialTab}
      projectId={projectId}
      runId={runId}
      scenario={scenario}
    />
  );
}
