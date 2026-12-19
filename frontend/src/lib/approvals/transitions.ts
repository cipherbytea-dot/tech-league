import type { RunStatus } from "@/lib/api/types";

import type {
  ApprovalData,
  ApprovalDecisionState,
  EndorsementState,
} from "./model";

/** Menandai Persetujuan Final tersimpan dan mengunci keputusan per temuan. */
export function withFinalApprovalSubmitted(
  data: ApprovalData,
  status: RunStatus,
  label: string | null,
): ApprovalData {
  return {
    ...data,
    contextNotice: null,
    decidedAtLabel: label,
    pendingApproval: false,
    runStatus: status,
  };
}

export function withRunStatus(
  data: ApprovalData,
  status: RunStatus,
): ApprovalData {
  return { ...data, runStatus: status };
}

export function withFindingDecision(
  data: ApprovalData,
  findingId: string,
  state: ApprovalDecisionState,
): ApprovalData {
  return {
    ...data,
    decisions: { ...data.decisions, [findingId]: state },
  };
}

export function withEndorsement(
  data: ApprovalData,
  endorsement: EndorsementState,
): ApprovalData {
  return { ...data, endorsement };
}
