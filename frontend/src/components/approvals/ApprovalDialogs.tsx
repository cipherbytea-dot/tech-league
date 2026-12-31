"use client";

import {
  initialDecision,
  type ApprovalData,
} from "@/lib/approvals/model";
import type { ApprovalController } from "@/lib/approvals/useApprovalGate";

import { FindingDecisionDialog } from "./FindingDecisionDialog";

interface ApprovalDialogsProps {
  data: ApprovalData;
  controller: ApprovalController;
  editFindingId: string | null;
  onCloseEdit: () => void;
}

export function ApprovalDialogs({
  data,
  controller,
  editFindingId,
  onCloseEdit,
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
    </>
  );
}
