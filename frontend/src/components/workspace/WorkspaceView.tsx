"use client";

import { useState } from "react";

import { resolveDemoMode } from "@/lib/auth/guards";
import { isTokenValid } from "@/lib/auth/token";
import type {
  WorkspaceScenario,
  WorkspaceTab,
  WorkspaceViewMode,
} from "@/lib/workspace/model";

import { DemoAuditWorkspace } from "./DemoAuditWorkspace";
import { LiveWorkspaceView } from "./LiveWorkspaceView";

interface WorkspaceViewProps {
  projectId: string;
  runId?: string | null;
  demo: boolean;
  initialTab: WorkspaceTab;
  initialView: WorkspaceViewMode;
  scenario: WorkspaceScenario;
}

export function WorkspaceView({
  projectId,
  runId,
  demo,
  initialTab,
  initialView,
  scenario,
}: WorkspaceViewProps) {
  const [view, setView] = useState<WorkspaceViewMode>(initialView);
  // Sesi valid selalu memakai data API; data demo sintetis hanya untuk
  // pengunjung tanpa sesi, sama seperti Beranda.
  const effectiveDemo = resolveDemoMode(demo, isTokenValid());

  if (effectiveDemo) {
    return (
      <DemoAuditWorkspace
        initialTab={initialTab}
        onViewChange={setView}
        projectId={projectId}
        scenario={scenario}
        view={view}
      />
    );
  }

  return (
    <LiveWorkspaceView
      demo={false}
      initialTab={initialTab}
      onViewChange={setView}
      projectId={projectId}
      runId={runId}
      scenario={scenario}
      view={view}
    />
  );
}
