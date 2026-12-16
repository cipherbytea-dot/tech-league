import { apiFetch, apiFetchBlob } from "@/lib/api/client";
import type {
  Paginated,
  RevisionDiff,
  RevisionFile,
  RevisionSummary,
} from "@/lib/api/types";

export function listProjectRevisions(
  projectId: string,
  limit = 20,
): Promise<Paginated<RevisionSummary>> {
  return apiFetch<Paginated<RevisionSummary>>(
    `/projects/${projectId}/revisions?limit=${limit}`,
  );
}

export function getRevisionDiff(revisionId: string): Promise<RevisionDiff> {
  return apiFetch<RevisionDiff>(`/revisions/${revisionId}/diff`);
}

function filenameFromDisposition(header: string | null, fallback: string): string {
  if (!header) {
    return fallback;
  }
  const match = header.match(/filename="?([^";]+)"?/i);
  return match?.[1] ?? fallback;
}

export async function downloadRevisionFile(
  revisionId: string,
  fallbackName = "revisi.docx",
): Promise<RevisionFile> {
  const response = await apiFetchBlob(`/revisions/${revisionId}/file`);
  return {
    blob: await response.blob(),
    filename: filenameFromDisposition(
      response.headers.get("Content-Disposition"),
      fallbackName,
    ),
  };
}
