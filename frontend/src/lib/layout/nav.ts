/** Tujuan tautan proyek saat pengguna belum punya proyek sama sekali. */
export const EMPTY_WORKSPACE_HREF = "/ruang-kerja";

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

/** Tautan item sidebar; tanpa proyek kembali ke empty state Ruang Kerja. */
export function projectNavHref(
  projectId: string | null,
  path: "ruang-kerja" | "persetujuan" | "riwayat",
): string {
  return projectId ? `/projects/${projectId}/${path}` : EMPTY_WORKSPACE_HREF;
}
