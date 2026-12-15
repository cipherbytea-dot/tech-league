import { apiFetch } from "@/lib/api/client";
import type {
  Paginated,
  Reference,
  ReferenceCounts,
  ReferenceStatus,
  ReverifyReferenceResponse,
  VerificationAttempt,
} from "@/lib/api/types";

export interface ListReferencesParams {
  status?: ReferenceStatus;
  q?: string;
  limit?: number;
  offset?: number;
}

export function listReferences(
  projectId: string,
  params: ListReferencesParams = {},
): Promise<Paginated<Reference>> {
  const query = new URLSearchParams();
  if (params.status) {
    query.set("status", params.status);
  }
  if (params.q) {
    query.set("q", params.q);
  }
  if (params.limit !== undefined) {
    query.set("limit", String(params.limit));
  }
  if (params.offset !== undefined) {
    query.set("offset", String(params.offset));
  }

  const suffix = query.size > 0 ? `?${query}` : "";
  return apiFetch<Paginated<Reference>>(
    `/projects/${projectId}/references${suffix}`,
  );
}

export function getReferenceSummary(
  projectId: string,
): Promise<ReferenceCounts> {
  return apiFetch<ReferenceCounts>(`/projects/${projectId}/references/summary`);
}

export function listReferenceAttempts(
  referenceId: string,
  params: { limit?: number; offset?: number } = {},
): Promise<Paginated<VerificationAttempt>> {
  const query = new URLSearchParams();
  if (params.limit !== undefined) {
    query.set("limit", String(params.limit));
  }
  if (params.offset !== undefined) {
    query.set("offset", String(params.offset));
  }

  const suffix = query.size > 0 ? `?${query}` : "";
  return apiFetch<Paginated<VerificationAttempt>>(
    `/references/${referenceId}/attempts${suffix}`,
  );
}

export function reverifyReference(
  referenceId: string,
): Promise<ReverifyReferenceResponse> {
  return apiFetch<ReverifyReferenceResponse>(
    `/references/${referenceId}/reverify`,
    { method: "POST" },
  );
}
