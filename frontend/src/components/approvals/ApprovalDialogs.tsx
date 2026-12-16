"use client";

import {
  initialDecision,
  type ApprovalGateData,
} from "@/lib/approvals/model";
import type { ApprovalGateController } from "@/lib/approvals/useApprovalGate";

import { EndorsementDialog } from "./EndorsementDialog";
import { FindingDecisionDialog } from "./FindingDecisionDialog";
import { Gate2AuthorizeDialog } from "./Gate2AuthorizeDialog";
import { Gate2RejectDialog } from "./Gate2RejectDialog";

interface ApprovalDialogsProps {
  data: ApprovalGateData;
  controller: ApprovalGateController;
  editFindingId: string | null;
  onCloseEdit: () => void;
  uploadOpen: boolean;
  onCloseUpload: () => void;
  authorizeOpen: boolean;
  onCloseAuthorize: () => void;
  rejectOpen: boolean;
  onCloseReject: () => void;
}

export function ApprovalDialogs({
  data,
  controller,
  editFindingId,
  onCloseEdit,
  uploadOpen,
  onCloseUpload,
  authorizeOpen,
  onCloseAuthorize,
  rejectOpen,
  onCloseReject,
}: ApprovalDialogsProps) {
  const editFinding =
    data.findings.find((finding) => finding.id === editFindingId) ?? null;

  return (
    <>
      {editFinding ? (
        <FindingDecisionDialog
          finding={editFinding}
          key={editFinding.id}
          onClose={onCloseEdit}
          onSave={controller.saveFindingDecision}
          state={data.decisions[editFinding.id] ?? initialDecision()}
        />
      ) : null}
      {uploadOpen ? (
        <EndorsementDialog
          data={data}
          onClose={onCloseUpload}
          onSubmit={controller.uploadEndorsement}
        />
      ) : null}
      {authorizeOpen ? (
        <Gate2AuthorizeDialog
          data={data}
          onClose={onCloseAuthorize}
          onSubmit={(note) => controller.submitGate2("authorize", note)}
        />
      ) : null}
      {rejectOpen ? (
        <Gate2RejectDialog
          data={data}
          onClose={onCloseReject}
          onSubmit={(note) => controller.submitGate2("reject", note)}
        />
      ) : null}
    </>
  );
}
