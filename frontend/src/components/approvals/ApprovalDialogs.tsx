"use client";

import {
  initialDecision,
  type ApprovalData,
} from "@/lib/approvals/model";
import type { ApprovalController } from "@/lib/approvals/useApprovalGate";

import { EndorsementDialog } from "./EndorsementDialog";
import { FindingDecisionDialog } from "./FindingDecisionDialog";

interface ApprovalDialogsProps {
  data: ApprovalData;
  controller: ApprovalController;
  editFindingId: string | null;
  onCloseEdit: () => void;
  uploadOpen: boolean;
  onCloseUpload: () => void;
}

export function ApprovalDialogs({
  data,
  controller,
  editFindingId,
  onCloseEdit,
  uploadOpen,
  onCloseUpload,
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
    </>
  );
}
