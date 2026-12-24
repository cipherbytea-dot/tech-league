import type {
  ProjectListItem,
  ProjectStatus,
  ProposalType,
} from "@/lib/api/types";
import { PROPOSAL_TYPE_OPTIONS } from "@/lib/new-project/constants";

export type ProjectFilter = "all" | "needs_revision" | "submitted";

export interface ProjectTab {
  id: ProjectFilter;
  label: string;
  status?: ProjectStatus;
}

export const PROJECT_TABS: ProjectTab[] = [
  { id: "all", label: "Semua" },
  { id: "needs_revision", label: "Perlu Perbaikan", status: "needs_revision" },
  { id: "submitted", label: "Terkirim", status: "submitted" },
];

const STATUS_LABELS: Record<ProjectStatus, string> = {
  draft: "Draf",
  checking: "Sedang diperiksa",
  needs_revision: "Perlu Perbaikan",
  submitted: "Terkirim",
  archived: "Diarsipkan",
};

export function statusLabel(status: ProjectStatus): string {
  return STATUS_LABELS[status];
}

export function actionLabel(status: ProjectStatus): string {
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
  return `/projects/${projectId}/ruang-kerja`;
}

export function proposalTypeLabel(type: ProposalType | undefined): string {
  return (
    PROPOSAL_TYPE_OPTIONS.find((option) => option.value === type)?.label ??
    "Proposal"
  );
}

export function schemeDisplayName(
  project: Pick<ProjectListItem, "scheme_name" | "proposal_type">,
): string {
  const schemeName = project.scheme_name.trim();
  if (schemeName) {
    return schemeName;
  }
  return proposalTypeLabel(project.proposal_type);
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
      project.scheme_name.toLowerCase().includes(term) ||
      schemeDisplayName(project).toLowerCase().includes(term)
    );
  });
}

export interface ProjectSummary {
  openPenggugur: number;
  projectsWithPenggugur: number;
  retractedArticles: number;
}

export function summarizeProjects(projects: ProjectListItem[]): ProjectSummary {
  const open = projects.filter(
    (project) => project.status !== "submitted" && project.status !== "archived",
  );

  return {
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
