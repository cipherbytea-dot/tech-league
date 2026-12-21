/** Tujuan tautan proyek saat pengguna belum punya proyek sama sekali. */
export const EMPTY_WORKSPACE_HREF = "/ruang-kerja";
export const EMPTY_APPROVALS_HREF = "/persetujuan";
export const EMPTY_HISTORY_HREF = "/riwayat";

type ProjectNavPath = "ruang-kerja" | "persetujuan" | "riwayat";

const EMPTY_HREFS: Record<ProjectNavPath, string> = {
  "ruang-kerja": EMPTY_WORKSPACE_HREF,
  persetujuan: EMPTY_APPROVALS_HREF,
  riwayat: EMPTY_HISTORY_HREF,
};

/**
 * Proyek yang dipakai tautan sidebar: proyek pada route bila ada, lalu proyek
 * terakhir milik pengguna. `null` berarti belum ada proyek yang bisa dibuka.
 */
export function sidebarProjectId(
  routeId: string | null,
  latestProjectId: string | null,
): string | null {
  if (routeId && routeId !== "new") {
    return routeId;
  }
  return latestProjectId ?? null;
}

/** Tautan item sidebar; tanpa proyek menuju empty state layar itu sendiri. */
export function projectNavHref(
  projectId: string | null,
  path: ProjectNavPath,
): string {
  return projectId ? `/projects/${projectId}/${path}` : EMPTY_HREFS[path];
}
