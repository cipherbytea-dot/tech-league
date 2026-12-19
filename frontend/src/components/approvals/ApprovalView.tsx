"use client";

import type { ApprovalScenario } from "@/lib/approvals/model";
import { useApprovalGate } from "@/lib/approvals/useApprovalGate";

import { ApprovalLoadState } from "./ApprovalLoadState";
import { ApprovalScreen } from "./ApprovalScreen";

interface ApprovalViewProps {
  demo: boolean;
  projectId: string;
  runId: string | null;
  scenario: ApprovalScenario;
}

export function ApprovalView({
  demo,
  projectId,
  runId,
  scenario,
}: ApprovalViewProps) {
  const controller = useApprovalGate({
    mode: demo ? "demo" : "live",
    projectId,
    runId,
    scenario,
  });

  if (controller.loading || controller.loadError || !controller.data) {
    return (
      <ApprovalLoadState
        error={controller.loadError}
        loading={controller.loading}
        onRetry={controller.retry}
      />
    );
  }

  return (
    <ApprovalScreen
      controller={controller}
      data={controller.data}
      demo={demo}
      runId={runId}
    />
  );
}
