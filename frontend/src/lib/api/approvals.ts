import { apiFetch } from "@/lib/api/client";
import type {
  Gate1DecisionRequest,
  Gate1Response,
  Gate2Request,
  Gate2Response,
  RunApprovals,
} from "@/lib/api/types";

export function getRunApprovals(runId: string): Promise<RunApprovals> {
  return apiFetch<RunApprovals>(`/runs/${runId}/approvals`);
}

/**
 * Menyimpan keputusan Gerbang 1. Kunci idempotensi dikirim pemanggil agar
 * percobaan ulang dengan isi sama tidak menulis keputusan ganda.
 */
export function submitGate1(
  runId: string,
  decisions: Gate1DecisionRequest[],
  idempotencyKey: string,
): Promise<Gate1Response> {
  return apiFetch<Gate1Response>(`/runs/${runId}/gate1`, {
    body: JSON.stringify({ decisions }),
    headers: { "Idempotency-Key": idempotencyKey },
    method: "POST",
  });
}

/** Mengirim otorisasi atau penolakan Gerbang 2 oleh peninjau yang ditugaskan. */
export function submitGate2(
  runId: string,
  input: Gate2Request,
  idempotencyKey: string,
): Promise<Gate2Response> {
  return apiFetch<Gate2Response>(`/runs/${runId}/gate2`, {
    body: JSON.stringify(input),
    headers: { "Idempotency-Key": idempotencyKey },
    method: "POST",
  });
}
