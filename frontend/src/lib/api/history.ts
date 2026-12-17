import { apiFetch, apiFetchBlob } from "@/lib/api/client";
import type {
  ArtifactSummary,
  AuditEntry,
  MonitoringResponse,
  MonitoringRunNowResponse,
  Paginated,
  RevisionDiff,
  RevisionSummary,
} from "@/lib/api/types";

export function getProjectMonitoring(
  projectId: string,
): Promise<MonitoringResponse> {
  return apiFetch<MonitoringResponse>(`/projects/${projectId}/monitoring`);
}

export function runProjectMonitoring(
  projectId: string,
): Promise<MonitoringRunNowResponse> {
  return apiFetch<MonitoringRunNowResponse>(
    `/projects/${projectId}/monitoring/run-now`,
    { method: "POST" },
  );
}

export function acknowledgeMonitoringAlert(alertId: string): Promise<void> {
  return apiFetch<void>(`/monitoring-alerts/${alertId}/acknowledge`, {
    method: "POST",
  });
}

export function listProjectAudit(
  projectId: string,
  params: { limit?: number; offset?: number } = {},
): Promise<Paginated<AuditEntry>> {
  const query = new URLSearchParams();
  if (params.limit !== undefined) {
    query.set("limit", String(params.limit));
  }
  if (params.offset !== undefined) {
    query.set("offset", String(params.offset));
  }
  const suffix = query.size > 0 ? `?${query}` : "";
  return apiFetch<Paginated<AuditEntry>>(
    `/projects/${projectId}/audit${suffix}`,
  );
}

export function listProjectRevisions(
  projectId: string,
  params: { limit?: number; offset?: number } = {},
): Promise<Paginated<RevisionSummary>> {
  const query = new URLSearchParams();
  if (params.limit !== undefined) {
    query.set("limit", String(params.limit));
  }
  if (params.offset !== undefined) {
    query.set("offset", String(params.offset));
  }
  const suffix = query.size > 0 ? `?${query}` : "";
  return apiFetch<Paginated<RevisionSummary>>(
    `/projects/${projectId}/revisions${suffix}`,
  );
}

export function getRevisionDiff(revisionId: string): Promise<RevisionDiff> {
  return apiFetch<RevisionDiff>(`/revisions/${revisionId}/diff`);
}

export function listProjectArtifacts(
  projectId: string,
  params: { limit?: number; offset?: number } = {},
): Promise<Paginated<ArtifactSummary>> {
  const query = new URLSearchParams();
  if (params.limit !== undefined) {
    query.set("limit", String(params.limit));
  }
  if (params.offset !== undefined) {
    query.set("offset", String(params.offset));
  }
  const suffix = query.size > 0 ? `?${query}` : "";
  return apiFetch<Paginated<ArtifactSummary>>(
    `/projects/${projectId}/artifacts${suffix}`,
  );
}

export function downloadDocumentBlob(documentId: string): Promise<Blob> {
  return apiFetchBlob(`/documents/${documentId}/file`);
}

export function downloadArtifactBlob(artifactId: string): Promise<Blob> {
  return apiFetchBlob(`/artifacts/${artifactId}/file`);
}
