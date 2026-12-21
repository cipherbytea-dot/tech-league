"use client";

import { resolveDemoMode } from "@/lib/auth/guards";
import { isTokenValid } from "@/lib/auth/token";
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
  // Sesi valid selalu memakai data API; data demo sintetis hanya untuk
  // pengunjung tanpa sesi, sama seperti Beranda.
  const effectiveDemo = resolveDemoMode(demo, isTokenValid());

  if (effectiveDemo) {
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
