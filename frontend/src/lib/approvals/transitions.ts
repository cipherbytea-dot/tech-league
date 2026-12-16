import type { Gate2Package } from "@/lib/api/types";

import type {
  ApprovalDecisionState,
  ApprovalGateData,
  EndorsementState,
} from "./model";

/** Menandai Gerbang 1 tersimpan tanpa menghapus keputusan yang sudah dibuat. */
export function withGate1Submitted(
  data: ApprovalGateData,
  label: string | null,
): ApprovalGateData {
  return {
    ...data,
    contextNotice: null,
    gate1Submitted: true,
    gate1SubmittedLabel: label,
  };
}

export function withFindingDecision(
  data: ApprovalGateData,
  findingId: string,
  state: ApprovalDecisionState,
): ApprovalGateData {
  return {
    ...data,
    decisions: { ...data.decisions, [findingId]: state },
  };
}

export function withEndorsement(
  data: ApprovalGateData,
  endorsement: EndorsementState,
): ApprovalGateData {
  return { ...data, endorsement };
}

interface Gate2AuthorizedOptions {
  label: string | null;
  finalPackage?: Gate2Package | null;
  outputFiles?: string[];
}

/** Mencatat otorisasi Peninjau dan mempertahankan paket yang sudah ada. */
export function withGate2Authorized(
  data: ApprovalGateData,
  options: Gate2AuthorizedOptions,
): ApprovalGateData {
  return {
    ...data,
    contextNotice: null,
    finalPackage:
      options.finalPackage === undefined
        ? data.finalPackage
        : options.finalPackage,
    gate2Authorized: true,
    gate2AuthorizedLabel: options.label,
    gate2Rejected: false,
    outputFiles: options.outputFiles ?? data.outputFiles,
  };
}

export function withGate2Rejected(data: ApprovalGateData): ApprovalGateData {
  return {
    ...data,
    contextNotice: null,
    finalPackage: null,
    gate2Authorized: false,
    gate2AuthorizedLabel: null,
    gate2Rejected: true,
  };
}
