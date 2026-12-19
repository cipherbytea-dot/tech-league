import { apiFetch } from "@/lib/api/client";
import type {
  FinalApprovalDecisionRequest,
  FinalApprovalResponse,
  RunApprovals,
} from "@/lib/api/types";

export function getRunApprovals(runId: string): Promise<RunApprovals> {
  return apiFetch<RunApprovals>(`/runs/${runId}/approvals`);
}

/**
 * Menyimpan Persetujuan Final untuk seluruh temuan terbuka. Kunci idempotensi
 * dikirim pemanggil agar percobaan ulang tidak menulis keputusan ganda.
 */
export function submitFinalApproval(
  runId: string,
  decisions: FinalApprovalDecisionRequest[],
  idempotencyKey: string,
): Promise<FinalApprovalResponse> {
  return apiFetch<FinalApprovalResponse>(`/runs/${runId}/final-approval`, {
    body: JSON.stringify({ decisions }),
    headers: { "Idempotency-Key": idempotencyKey },
    method: "POST",
  });
}
