"use client";

import { useState } from "react";

import type { FindingView } from "@/lib/workspace/model";
import type { AuditWorkspaceController } from "@/lib/workspace/useAuditWorkspace";

import { AuditHeaderActions } from "./AuditHeaderActions";
import { AuditWorkspaceBody } from "./AuditWorkspaceBody";
import { MarkRevisionDialog } from "./MarkRevisionDialog";
import { OutageQueueTable } from "./OutageQueueTable";
import { ProjectHeading } from "./ProjectHeading";
import { ShareLinkManager } from "@/components/share/ShareLinkManager";
import { SourceOutagePanel } from "./SourceOutagePanel";
import { WorkspaceNoticeBanner } from "./WorkspaceNoticeBanner";

interface AuditWorkspaceScreenProps {
  projectId: string;
  workspace: AuditWorkspaceController;
}

export function AuditWorkspaceScreen({
  projectId,
  workspace,
}: AuditWorkspaceScreenProps) {
  const [revisionTarget, setRevisionTarget] = useState<FindingView | null>(null);
  const totalReferences =
    workspace.referenceCounts.total || workspace.references.length;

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

        {workspace.showOutage && workspace.outage ? (
          <>
            <SourceOutagePanel
              outage={workspace.outage}
              totalCount={totalReferences}
            />
            <OutageQueueTable
              total={totalReferences}
              views={workspace.references}
            />
          </>
        ) : (
          <>
            {workspace.findingsNotice && workspace.tab === "temuan" ? (
              <WorkspaceNoticeBanner
                message={workspace.findingsNotice}
                tone="neutral"
              />
            ) : null}
            <AuditWorkspaceBody
              onOpenRevision={setRevisionTarget}
              workspace={workspace}
            />
          </>
        )}

        {!workspace.showOutage && workspace.project ? (
          <ShareLinkManager projectId={projectId} />
        ) : null}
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
