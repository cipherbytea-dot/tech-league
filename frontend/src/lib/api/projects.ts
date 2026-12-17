import { apiFetch } from "@/lib/api/client";
import type {
  ConsentResponse,
  CreateProjectInput,
  CreatedProject,
  Paginated,
  ProjectList,
  ProjectStatus,
  RulesetSummary,
} from "@/lib/api/types";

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

const RULESET_LIMIT = 100;

export function getRulesets(): Promise<Paginated<RulesetSummary>> {
  return apiFetch<Paginated<RulesetSummary>>(
    `/rulesets?limit=${RULESET_LIMIT}`,
  );
}

export function createProject(
  input: CreateProjectInput,
): Promise<CreatedProject> {
  return apiFetch<CreatedProject>("/projects", {
    body: JSON.stringify(input),
    method: "POST",
  });
}

export function postConsent(projectId: string): Promise<ConsentResponse> {
  return apiFetch<ConsentResponse>(`/projects/${projectId}/consent`, {
    body: JSON.stringify({ accepted: true }),
    method: "POST",
  });
}

/** Menghapus proyek secara permanen (kontrak 5.4); backend dapat menjawab 404/405. */
export function deleteProject(projectId: string): Promise<void> {
  return apiFetch<void>(`/projects/${projectId}`, {
    method: "DELETE",
  });
}
