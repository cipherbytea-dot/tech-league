import type {
  ProjectListItem,
  ProjectStatus,
} from "@/lib/api/types";

export type ProjectFilter =
  | "all"
  | "needs_revision"
  | "awaiting_review"
  | "submitted";

export interface ProjectTab {
  id: ProjectFilter;
  label: string;
  status?: ProjectStatus;
}

export const PROJECT_TABS: ProjectTab[] = [
  { id: "all", label: "Semua" },
  { id: "needs_revision", label: "Perlu Perbaikan", status: "needs_revision" },
  { id: "awaiting_review", label: "Menunggu Peninjau", status: "awaiting_review" },
  { id: "submitted", label: "Terkirim", status: "submitted" },
];

const STATUS_LABELS: Record<ProjectStatus, string> = {
  draft: "Draf",
  checking: "Sedang diperiksa",
  needs_revision: "Perlu Perbaikan",
  awaiting_review: "Menunggu Peninjau",
  submitted: "Terkirim",
  archived: "Diarsipkan",
};

export function statusLabel(status: ProjectStatus): string {
  return STATUS_LABELS[status];
}

export function actionLabel(status: ProjectStatus): string {
  if (status === "awaiting_review") {
    return "Minta Persetujuan";
  }
  if (status === "submitted" || status === "archived") {
    return "Lihat Riwayat";
  }
  return "Periksa";
}

export function actionVariant(
  status: ProjectStatus,
): "primary" | "outline" {
  return status === "needs_revision" ||
    status === "draft" ||
    status === "checking"
    ? "primary"
    : "outline";
}

export function projectActionHref(
  projectId: string,
  status: ProjectStatus,
): string {
  if (status === "submitted" || status === "archived") {
    return `/projects/${projectId}/riwayat`;
  }
  if (status === "awaiting_review") {
    return `/projects/${projectId}/persetujuan`;
  }
  return `/projects/${projectId}/ruang-kerja`;
}

export function schemeLabel(schemeName: string): string {
  return schemeName.replace(/\s*\(?\b(19|20)\d{2}\)?$/u, "").trim();
}

export function deadlineCountdown(daysRemaining: number): string {
  if (daysRemaining > 0) {
    return `${daysRemaining} hari lagi`;
  }
  if (daysRemaining === 0) {
    return "Hari ini";
  }
  return `Lewat ${Math.abs(daysRemaining)} hari`;
}

export function deadlineDate(label: string): string {
  return label.split(",")[0] ?? label;
}

export function filterProjects(
  projects: ProjectListItem[],
  filter: ProjectFilter,
  query: string,
): ProjectListItem[] {
  const term = query.trim().toLowerCase();
  return projects.filter((project) => {
    const tab = PROJECT_TABS.find((item) => item.id === filter);
    if (tab?.status && project.status !== tab.status) {
      return false;
    }
    if (!term) {
      return true;
    }
    return (
      project.title.toLowerCase().includes(term) ||
      project.scheme_name.toLowerCase().includes(term)
    );
  });
}

export interface ProjectSummary {
  nearestDeadline: ProjectListItem | null;
  openPenggugur: number;
  projectsWithPenggugur: number;
  retractedArticles: number;
}

export function summarizeProjects(projects: ProjectListItem[]): ProjectSummary {
  const open = projects.filter(
    (project) => project.status !== "submitted" && project.status !== "archived",
  );
  const nearestDeadline = open.reduce<ProjectListItem | null>(
    (nearest, project) =>
      nearest === null ||
      project.days_remaining_wib < nearest.days_remaining_wib
        ? project
        : nearest,
    null,
  );

  return {
    nearestDeadline,
    openPenggugur: open.reduce(
      (total, project) => total + project.penggugur_open,
      0,
    ),
    projectsWithPenggugur: open.filter((project) => project.penggugur_open > 0)
      .length,
    retractedArticles: projects.reduce(
      (total, project) => total + (project.retracted_count ?? 0),
      0,
    ),
  };
}
