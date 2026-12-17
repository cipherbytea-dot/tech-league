"use client";

import type { HistoryParams } from "@/lib/history/params";
import type { HistoryScenario } from "@/lib/history/model";
import { resolveComparison } from "@/lib/history/versions";
import { useHistory } from "@/lib/history/useHistory";

import { AppendixScreen } from "./AppendixScreen";
import { ComparisonScreen } from "./ComparisonScreen";
import { HistoryDeletedState } from "./HistoryDeletedState";
import { HistoryLoadState } from "./HistoryLoadState";
import { HistoryScreen } from "./HistoryScreen";

interface HistoryViewProps {
  demo: boolean;
  projectId: string;
  scenario: HistoryScenario;
  params: HistoryParams;
}

export function HistoryView({
  demo,
  projectId,
  scenario,
  params,
}: HistoryViewProps) {
  const controller = useHistory({
    initialDeleteOpen: params.deleteModal,
    mode: demo ? "demo" : "live",
    projectId,
    scenario,
  });

  if (controller.loading || controller.loadError || !controller.data) {
    return (
      <HistoryLoadState
        error={controller.loadError}
        loading={controller.loading}
        onRetry={controller.retry}
      />
    );
  }

  const data = controller.data;
  const scenarioParam = demo ? scenario : null;

  if (data.deleted) {
    return <HistoryDeletedState title={data.title} />;
  }

  if (params.view === "lampiran") {
    return (
      <AppendixScreen data={data} projectId={projectId} scenario={scenarioParam} />
    );
  }

  if (params.view === "bandingkan") {
    const comparison = resolveComparison(
      data.comparisons,
      params.compareKey,
      data.versions,
    );
    return (
      <ComparisonScreen
        comparison={comparison}
        data={data}
        downloading={controller.downloadingFinal}
        onDownloadFinal={() => {
          void controller.downloadFinal();
        }}
        projectId={projectId}
        scenario={scenarioParam}
      />
    );
  }

  return (
    <HistoryScreen
      controller={controller}
      downloading={controller.downloadingFinal}
      projectId={projectId}
      scenario={scenarioParam}
    />
  );
}
