"use client";

import type {
  WorkspaceScenario,
  WorkspaceTab,
} from "@/lib/workspace/model";
import { useAuditWorkspace } from "@/lib/workspace/useAuditWorkspace";

import { AuditWorkspaceScreen } from "./AuditWorkspaceScreen";

interface DemoAuditWorkspaceProps {
  projectId: string;
  initialTab: WorkspaceTab;
  scenario: WorkspaceScenario;
}

export function DemoAuditWorkspace({
  projectId,
  initialTab,
  scenario,
}: DemoAuditWorkspaceProps) {
  const workspace = useAuditWorkspace({
    events: [],
    initialTab,
    mode: "demo",
    project: null,
    projectId,
    run: null,
    runId: null,
    scenario,
  });

  return <AuditWorkspaceScreen projectId={projectId} workspace={workspace} />;
}
