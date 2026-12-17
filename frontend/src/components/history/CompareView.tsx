"use client";

import { CompareScreen } from "@/components/history/CompareScreen";
import { HistoryErrorNotice } from "@/components/history/HistoryErrorNotice";
import { HistoryLoadState } from "@/components/history/HistoryLoadState";
import type { Role } from "@/lib/api/types";
import { useCompareData } from "@/lib/history/useCompareData";
import { useHistoryActions } from "@/lib/history/useHistoryActions";

interface CompareViewProps {
  projectId: string;
  revisionId: string | null;
  demo: boolean;
  demoRole: Role;
}

export function CompareView({
  projectId,
  revisionId,
  demo,
  demoRole,
}: CompareViewProps) {
  const controller = useCompareData(projectId, revisionId, demo, demoRole);
  const actions = useHistoryActions(demo);

  if (controller.loading || controller.error || !controller.data) {
    return (
      <HistoryLoadState
        error={controller.error}
        loading={controller.loading}
        onRetry={() => window.location.reload()}
      />
    );
  }

  const { diff, project } = controller.data;
  return (
    <>
      <CompareScreen
        diff={diff}
        onDownload={() => {
          void actions.downloadRevision(diff.revision_id, diff.output.filename);
        }}
        pending={actions.pending === "revision"}
        projectId={projectId}
        projectTitle={project.title}
        schemeName={project.scheme_name}
      />
      <HistoryErrorNotice
        message={actions.error ?? actions.notice}
        tone={actions.error ? "error" : "info"}
      />
    </>
  );
}
