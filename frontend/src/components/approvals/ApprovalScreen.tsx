"use client";

import { useState } from "react";

import type { ApprovalData } from "@/lib/approvals/model";
import type { ApprovalController } from "@/lib/approvals/useApprovalGate";

import { ApprovalComparisonSection } from "./ApprovalComparisonSection";
import { ApprovalDialogs } from "./ApprovalDialogs";
import { ApprovalHeading } from "./ApprovalHeading";
import { ApprovalNotices } from "./ApprovalNotices";
import { FinalApprovalCard } from "./FinalApprovalCard";
import { ReadinessCard } from "./ReadinessCard";
import { RevisionDiffPanel } from "./RevisionDiffPanel";

interface ApprovalScreenProps {
  data: ApprovalData;
  controller: ApprovalController;
  demo: boolean;
  runId: string | null;
}

export function ApprovalScreen({
  controller,
  data,
  demo,
  runId,
}: ApprovalScreenProps) {
  const [editFindingId, setEditFindingId] = useState<string | null>(null);
  const [uploadOpen, setUploadOpen] = useState(false);

  return (
    <div className="animate-fade-in-up mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <ApprovalHeading data={data} projectId={data.projectId} />

      <div className="mt-gutter-lg">
        <ApprovalNotices
          contextNotice={data.contextNotice}
          notice={controller.notice}
          onDismissNotice={controller.clearNotice}
        />
      </div>

      <div className="mt-gutter-lg grid gap-gutter-lg lg:grid-cols-[minmax(0,1fr)_380px]">
        <div className="min-w-0 space-y-gutter-lg">
          <RevisionDiffPanel
            enabled={!demo}
            projectId={data.projectId}
            refreshToken={String(data.pendingApproval)}
            runId={runId}
          />
          <ApprovalComparisonSection
            controller={controller}
            data={data}
            onOpenEdit={setEditFindingId}
            onOpenUpload={() => setUploadOpen(true)}
          />
        </div>

        <aside className="space-y-gutter-md">
          <ReadinessCard data={data} />
          <FinalApprovalCard
            busy={controller.submitting}
            confirmed={controller.confirmed}
            data={data}
            onConfirmedChange={controller.setConfirmed}
            onApproveAll={() => {
              void controller.approveAll();
            }}
            onSubmit={() => {
              void controller.submitFinalApproval();
            }}
            onSubmitConfirmed={controller.submitFinalApprovalConfirmed}
          />
        </aside>
      </div>

      <ApprovalDialogs
        controller={controller}
        data={data}
        editFindingId={editFindingId}
        onCloseEdit={() => setEditFindingId(null)}
        onCloseUpload={() => setUploadOpen(false)}
        uploadOpen={uploadOpen}
      />
    </div>
  );
}
