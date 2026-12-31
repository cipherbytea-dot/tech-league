"use client";

import { useState } from "react";

import type { ChatController } from "@/lib/workspace/chat";
import type {
  FindingView,
  WorkspaceViewMode,
} from "@/lib/workspace/model";
import type { AuditWorkspaceController } from "@/lib/workspace/useAuditWorkspace";

import { AuditHeaderActions } from "./AuditHeaderActions";
import { AuditWorkspaceBody } from "./AuditWorkspaceBody";
import { MarkRevisionDialog } from "./MarkRevisionDialog";
import { ProjectHeading } from "./ProjectHeading";
import { WorkspaceNoticeBanner } from "./WorkspaceNoticeBanner";

interface AuditWorkspaceScreenProps {
  chat: ChatController;
  projectId: string;
  view: WorkspaceViewMode;
  onViewChange: (view: WorkspaceViewMode) => void;
  workspace: AuditWorkspaceController;
}

export function AuditWorkspaceScreen({
  chat,
  projectId,
  view,
  onViewChange,
  workspace,
}: AuditWorkspaceScreenProps) {
  const [revisionTarget, setRevisionTarget] = useState<FindingView | null>(null);

  return (
    <div className="animate-fade-in-up mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      {workspace.project ? (
        <ProjectHeading
          actions={
            <AuditHeaderActions
              offline={workspace.showOutage}
              onReverify={() => {
                void workspace.reverify();
              }}
              onReviewFormat={workspace.dismissOutage}
              projectId={projectId}
              reverifying={workspace.reverifying}
            />
          }
          project={workspace.project}
        />
      ) : null}

      <div className="mt-gutter-xl space-y-gutter-md">
        {workspace.notice ? (
          <WorkspaceNoticeBanner
            message={workspace.notice.message}
            onDismiss={workspace.clearNotice}
            tone={workspace.notice.tone}
          />
        ) : null}

        <AuditWorkspaceBody
          activeView={view}
          chat={chat}
          onOpenRevision={setRevisionTarget}
          onViewChange={onViewChange}
          workspace={workspace}
        />
      </div>

      {revisionTarget ? (
        <MarkRevisionDialog
          finding={revisionTarget}
          key={revisionTarget.id}
          onClose={() => setRevisionTarget(null)}
          onSave={workspace.saveRevision}
        />
      ) : null}
    </div>
  );
}
