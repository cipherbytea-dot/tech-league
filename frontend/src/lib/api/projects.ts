import { apiFetch } from "@/lib/api/client";
import type { ProjectList, ProjectStatus } from "@/lib/api/types";

export interface ListProjectsParams {
  status?: ProjectStatus;
  q?: string;
  limit?: number;
  offset?: number;
}

export function listProjects(
  params: ListProjectsParams = {},
): Promise<ProjectList> {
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
  return apiFetch<ProjectList>(`/projects${suffix}`);
}
