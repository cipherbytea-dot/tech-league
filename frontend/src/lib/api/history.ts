import { apiFetch, apiFetchBlob } from "@/lib/api/client";
import type {
  ArtifactItem,
  AuditLogItem,
  Paginated,
  ProjectMonitoring,
  ProjectRunItem,
  RevisionFile,
} from "@/lib/api/types";

export function listProjectRuns(
  projectId: string,
  limit = 100,
): Promise<Paginated<ProjectRunItem>> {
  return apiFetch<Paginated<ProjectRunItem>>(
    `/projects/${projectId}/runs?limit=${limit}`,
  );
}

export function listProjectAudit(
  projectId: string,
  limit = 100,
): Promise<Paginated<AuditLogItem>> {
  return apiFetch<Paginated<AuditLogItem>>(
    `/projects/${projectId}/audit?limit=${limit}`,
  );
}

export function listProjectArtifacts(
  projectId: string,
  limit = 100,
): Promise<Paginated<ArtifactItem>> {
  return apiFetch<Paginated<ArtifactItem>>(
    `/projects/${projectId}/artifacts?limit=${limit}`,
  );
}

export function getProjectMonitoring(
  projectId: string,
): Promise<ProjectMonitoring> {
  return apiFetch<ProjectMonitoring>(`/projects/${projectId}/monitoring`);
}

export function runMonitoringNow(
  projectId: string,
): Promise<{ project_id: string; status: string; checked: number }> {
  return apiFetch<{ project_id: string; status: string; checked: number }>(
    `/projects/${projectId}/monitoring/run-now`,
    { method: "POST" },
  );
}

export function acknowledgeMonitoringAlert(alertId: string): Promise<void> {
  return apiFetch<void>(`/monitoring-alerts/${alertId}/acknowledge`, {
    method: "POST",
  });
}

export function deleteProject(projectId: string): Promise<void> {
  return apiFetch<void>(`/projects/${projectId}`, { method: "DELETE" });
}

function filenameFromDisposition(header: string | null, fallback: string): string {
  if (!header) {
    return fallback;
  }
  const match = header.match(/filename="?([^";]+)"?/i);
  return match?.[1] ?? fallback;
}

export async function downloadArtifactFile(
  artifactId: string,
  fallbackName = "lampiran.pdf",
): Promise<RevisionFile> {
  const response = await apiFetchBlob(`/artifacts/${artifactId}/file`);
  return {
    blob: await response.blob(),
    filename: filenameFromDisposition(
      response.headers.get("Content-Disposition"),
      fallbackName,
    ),
  };
}
