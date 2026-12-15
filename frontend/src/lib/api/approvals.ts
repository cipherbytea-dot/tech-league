import { apiFetch } from "@/lib/api/client";
import type { RunApprovals } from "@/lib/api/types";

export function getRunApprovals(runId: string): Promise<RunApprovals> {
  return apiFetch<RunApprovals>(`/runs/${runId}/approvals`);
}
