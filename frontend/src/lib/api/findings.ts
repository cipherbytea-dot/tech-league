import { apiFetch } from "@/lib/api/client";
import type {
  Confidence,
  Finding,
  FindingStatus,
  Paginated,
  Severity,
} from "@/lib/api/types";

export interface ListFindingsParams {
  severity?: Severity;
  status?: FindingStatus;
  confidence?: Confidence;
  limit?: number;
  offset?: number;
}

export interface ListFindingsQuery extends ListFindingsParams {
  runId: string;
}

export function listRunFindings({
  runId,
  severity,
  status,
  confidence,
  limit,
  offset,
}: ListFindingsQuery): Promise<Paginated<Finding>> {
  const query = new URLSearchParams();
  if (severity) {
    query.set("severity", severity);
  }
  if (status) {
    query.set("status", status);
  }
  if (confidence) {
    query.set("confidence", confidence);
  }
  if (limit !== undefined) {
    query.set("limit", String(limit));
  }
  if (offset !== undefined) {
    query.set("offset", String(offset));
  }

  const suffix = query.size > 0 ? `?${query}` : "";
  return apiFetch<Paginated<Finding>>(`/runs/${runId}/findings${suffix}`);
}

export function getFinding(findingId: string): Promise<Finding> {
  return apiFetch<Finding>(`/findings/${findingId}`);
}
