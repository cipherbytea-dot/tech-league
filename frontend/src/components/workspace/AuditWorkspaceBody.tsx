import type { ChatController } from "@/lib/workspace/chat";
import type { FindingView } from "@/lib/workspace/model";
import type { AuditWorkspaceController } from "@/lib/workspace/useAuditWorkspace";

import { ChatPanel } from "./ChatPanel";
import { MeasurementSummaryCard } from "./MeasurementSummaryCard";
import { WorkspaceTabs } from "./WorkspaceTabs";
import {
  FindingDetailArea,
  ReferenceDetailArea,
} from "./WorkspaceDetailArea";
import {
  FindingListArea,
  ReferenceListArea,
} from "./WorkspaceListArea";

interface AuditWorkspaceBodyProps {
  chat: ChatController;
  workspace: AuditWorkspaceController;
  onOpenRevision: (finding: FindingView) => void;
}

export function AuditWorkspaceBody({
  chat,
  workspace,
  onOpenRevision,
}: AuditWorkspaceBodyProps) {
  const referenceCount =
    workspace.referenceCounts.total || workspace.references.length;

  return (
    <div className="grid gap-gutter-lg lg:grid-cols-12">
      <div className="lg:col-span-5">
        <ChatPanel chat={chat} />
      </div>
      <div className="space-y-gutter-lg lg:col-span-7">
        <div className="card-surface overflow-hidden">
          <WorkspaceTabs
            activeTab={workspace.tab}
            findingCount={workspace.findings.length}
            onChange={workspace.setTab}
            referenceCount={referenceCount}
          />
          <div className="animate-slide-in-8" key={`list-${workspace.tab}`}>
            {workspace.tab === "temuan" ? (
              <FindingListArea workspace={workspace} />
            ) : (
              <ReferenceListArea workspace={workspace} />
            )}
          </div>
        </div>
        <div className="animate-slide-in-8" key={`detail-${workspace.tab}`}>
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
  );
}
