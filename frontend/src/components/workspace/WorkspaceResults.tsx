import type { FindingView } from "@/lib/workspace/model";
import type { AuditWorkspaceController } from "@/lib/workspace/useAuditWorkspace";

import { MeasurementSummaryCard } from "./MeasurementSummaryCard";
import { OutageQueueTable } from "./OutageQueueTable";
import { SourceOutagePanel } from "./SourceOutagePanel";
import {
  FindingDetailArea,
  ReferenceDetailArea,
} from "./WorkspaceDetailArea";
import {
  FindingListArea,
  ReferenceListArea,
} from "./WorkspaceListArea";
import { WorkspaceNoticeBanner } from "./WorkspaceNoticeBanner";
import { WorkspaceTabs } from "./WorkspaceTabs";

interface WorkspaceResultsProps {
  onOpenRevision: (finding: FindingView) => void;
  workspace: AuditWorkspaceController;
}

export function WorkspaceResults({
  onOpenRevision,
  workspace,
}: WorkspaceResultsProps) {
  const referenceCount =
    workspace.referenceCounts.total || workspace.references.length;

  if (workspace.showOutage && workspace.outage) {
    return (
      <div
        aria-label="Hasil pemeriksaan"
        className="min-h-0 flex-1 space-y-gutter-md overflow-y-auto overscroll-contain bg-surface p-gutter-md sm:p-gutter-lg"
        tabIndex={0}
      >
        <SourceOutagePanel
          outage={workspace.outage}
          totalCount={referenceCount}
        />
        <OutageQueueTable
          total={referenceCount}
          views={workspace.references}
        />
      </div>
    );
  }

  return (
    <div
      aria-label="Hasil pemeriksaan"
      className="min-h-0 flex-1 overflow-y-auto overscroll-contain bg-surface p-gutter-md sm:p-gutter-lg"
      tabIndex={0}
    >
      <div className="space-y-gutter-md">
        {workspace.findingsNotice && workspace.tab === "temuan" ? (
          <WorkspaceNoticeBanner
            message={workspace.findingsNotice}
            tone="neutral"
          />
        ) : null}
        <div className="grid gap-gutter-lg lg:grid-cols-12">
          <div className="min-w-0 lg:col-span-5">
            <div className="card-surface overflow-hidden">
              <WorkspaceTabs
                activeTab={workspace.tab}
                findingCount={workspace.findings.length}
                onChange={workspace.setTab}
                referenceCount={referenceCount}
              />
              <div
                className="animate-slide-in-8"
                key={`list-${workspace.tab}`}
              >
                {workspace.tab === "temuan" ? (
                  <FindingListArea workspace={workspace} />
                ) : (
                  <ReferenceListArea workspace={workspace} />
                )}
              </div>
            </div>
          </div>
          <div className="min-w-0 space-y-gutter-lg lg:col-span-7">
            <div
              className="animate-slide-in-8"
              key={`detail-${workspace.tab}`}
            >
              {workspace.tab === "temuan" ? (
                <FindingDetailArea
                  onOpenRevision={onOpenRevision}
                  workspace={workspace}
                />
              ) : (
                <ReferenceDetailArea workspace={workspace} />
              )}
            </div>
            <MeasurementSummaryCard summary={workspace.measurements} />
          </div>
        </div>
      </div>
    </div>
  );
}
