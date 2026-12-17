import { apiFetch } from "@/lib/api/client";
import type {
  CancelRunResponse,
  Paginated,
  ProjectDetail,
  ProjectRunTimelineItem,
  Run,
  RunEvent,
  StartRunInput,
  StartRunResponse,
  ToolMeta,
} from "@/lib/api/types";

export function getProject(projectId: string): Promise<ProjectDetail> {
  return apiFetch<ProjectDetail>(`/projects/${projectId}`);
}

export function getRun(runId: string): Promise<Run> {
  return apiFetch<Run>(`/runs/${runId}`);
}

export function listRunEvents(
  runId: string,
  afterSeq: number,
  limit = 100,
): Promise<Paginated<RunEvent>> {
  const query = new URLSearchParams({
    after_seq: String(afterSeq),
    limit: String(limit),
  });
  return apiFetch<Paginated<RunEvent>>(`/runs/${runId}/events?${query}`);
}

export function cancelRun(runId: string): Promise<CancelRunResponse> {
  return apiFetch<CancelRunResponse>(`/runs/${runId}/cancel`, {
    method: "POST",
  });
}

export function getToolMeta(): Promise<Paginated<ToolMeta>> {
  return apiFetch<Paginated<ToolMeta>>("/meta/tools");
}

export function listProjectRuns(
  projectId: string,
  params: { limit?: number; offset?: number } = {},
): Promise<Paginated<ProjectRunTimelineItem>> {
  const query = new URLSearchParams();
  if (params.limit !== undefined) {
    query.set("limit", String(params.limit));
  }
  if (params.offset !== undefined) {
    query.set("offset", String(params.offset));
  }
  const suffix = query.size > 0 ? `?${query}` : "";
  return apiFetch<Paginated<ProjectRunTimelineItem>>(
    `/projects/${projectId}/runs${suffix}`,
  );
}

export function startRun(
  projectId: string,
  input: StartRunInput,
): Promise<StartRunResponse> {
  return apiFetch<StartRunResponse>(`/projects/${projectId}/runs`, {
    body: JSON.stringify(input),
    method: "POST",
  });
}
