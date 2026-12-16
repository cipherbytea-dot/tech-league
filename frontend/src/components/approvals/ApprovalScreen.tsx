"use client";

import { useState } from "react";

import type {
  ApprovalGateData,
} from "@/lib/approvals/model";
import type { ApprovalGateController } from "@/lib/approvals/useApprovalGate";

import { ApprovalComparisonSection } from "./ApprovalComparisonSection";
import { ApprovalDialogs } from "./ApprovalDialogs";
import { ApprovalHeading } from "./ApprovalHeading";
import { ApprovalNotices } from "./ApprovalNotices";
import { Gate1Card } from "./Gate1Card";
import { Gate2Card } from "./Gate2Card";
import { ReadinessCard } from "./ReadinessCard";
import { RevisionDiffPanel } from "./RevisionDiffPanel";
import { StageCards } from "./StageCards";

interface ApprovalScreenProps {
  data: ApprovalGateData;
  controller: ApprovalGateController;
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
  const [authorizeOpen, setAuthorizeOpen] = useState(false);
  const [rejectOpen, setRejectOpen] = useState(false);

  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <ApprovalHeading data={data} projectId={data.projectId} />
      <div className="mt-gutter-lg">
        <StageCards data={data} />
      </div>

      <ApprovalNotices
        contextNotice={data.contextNotice}
        notice={controller.notice}
        onDismissNotice={controller.clearNotice}
        roleNotice={data.roleNotice}
      />

      <div className="mt-gutter-lg grid gap-gutter-lg lg:grid-cols-[minmax(0,1fr)_380px]">
        <div className="min-w-0 space-y-gutter-lg">
          <RevisionDiffPanel
            enabled={!demo}
            projectId={data.projectId}
            refreshToken={`${data.gate1Submitted}-${data.gate2Authorized}`}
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
          <Gate1Card
            busy={controller.gate1Submitting}
            confirmed={controller.gate1Confirmed}
            data={data}
            onConfirmedChange={controller.setGate1Confirmed}
            onSubmit={() => {
              void controller.submitGate1();
            }}
          />
          <Gate2Card
            busy={controller.gate2Submitting}
            confirmed={controller.gate2Confirmed}
            data={data}
            onAuthorize={() => setAuthorizeOpen(true)}
            onConfirmedChange={controller.setGate2Confirmed}
            onReject={() => setRejectOpen(true)}
          />
        </aside>
      </div>

      <ApprovalDialogs
        authorizeOpen={authorizeOpen}
        controller={controller}
        data={data}
        editFindingId={editFindingId}
        onCloseAuthorize={() => setAuthorizeOpen(false)}
        onCloseEdit={() => setEditFindingId(null)}
        onCloseReject={() => setRejectOpen(false)}
        onCloseUpload={() => setUploadOpen(false)}
        rejectOpen={rejectOpen}
        uploadOpen={uploadOpen}
      />
    </div>
  );
}
