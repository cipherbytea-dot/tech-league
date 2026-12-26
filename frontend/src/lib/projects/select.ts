import type { ProjectListItem } from "@/lib/api/types";

export type ProjectSection = "persetujuan" | "ruang-kerja" | "riwayat";

/** Urutkan proyek dari pembaruan terbaru untuk fallback pemilih. */
export function sortProjectsByUpdated(
  projects: ProjectListItem[],
): ProjectListItem[] {
  return projects
    .slice()
    .sort((left, right) => right.updated_at.localeCompare(left.updated_at));
}

/** Proyek terbaru berdasarkan `updated_at`, atau null bila daftar kosong. */
export function latestProject(
  projects: ProjectListItem[],
): ProjectListItem | null {
  return sortProjectsByUpdated(projects)[0] ?? null;
}

/** Tautan layar proyek untuk pemilih dan redirect route tanpa proyek. */
export function projectSectionHref(
  projectId: string,
  section: ProjectSection,
): string {
  return `/projects/${projectId}/${section}`;
}

/** Jumlah proyek yang run terbarunya masih menunggu keputusan warisan. */
export function awaitingApprovalCount(projects: ProjectListItem[]): number {
  return projects.filter((project) => project.awaiting_approval).length;
}

/** Label opsi pemilih proyek yang menyebut status menunggu bila ada. */
export function projectOptionLabel(project: ProjectListItem): string {
  return project.awaiting_approval
    ? `${project.title} — menunggu persetujuan`
    : project.title;
}
