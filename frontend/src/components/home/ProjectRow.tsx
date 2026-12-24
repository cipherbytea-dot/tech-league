import Link from "next/link";

import {
  IconAlert,
  IconAlertCircle,
  IconCheckCircle,
  IconCircle,
  IconTrash,
} from "@/components/icons";
import type {
  ProjectDocumentBadge,
  ProjectListItem,
  ReferenceSummary,
} from "@/lib/api/types";
import {
  actionLabel,
  actionVariant,
  projectActionHref,
  schemeDisplayName,
  statusLabel,
} from "@/lib/home/summary";

const BADGE_STYLES: Record<ReferenceSummary["status"], string> = {
  problem: "border-error bg-error-container text-on-error-container",
  verified:
    "border-success bg-success-container text-on-success-container",
  review: "border-warning bg-warning-container text-on-warning-container",
};

function ReferenceBadge({ summary }: { summary: ReferenceSummary }) {
  const Icon =
    summary.status === "verified"
      ? IconCheckCircle
      : summary.status === "review"
        ? IconAlert
        : summary.icon === "retracted"
          ? IconCircle
          : IconAlertCircle;

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-sm border px-2.5 py-[5px] text-label-sm ${BADGE_STYLES[summary.status]}`}
    >
      {summary.icon === "retracted" ? (
        <Icon className="size-3 fill-current" />
      ) : (
        <Icon className="size-3" />
      )}
      {summary.label}
    </span>
  );
}

function DocumentChip({
  badge,
  status,
}: {
  badge: ProjectDocumentBadge;
  status: ProjectListItem["status"];
}) {
  const format = badge.format === "pdf" ? "PDF" : "Word";
  const parts = [badge.version_label, format];
  if (status === "submitted") {
    parts.push("Terkirim");
  }
  const estimate = badge.estimated ? " (perkiraan)" : "";

  return (
    <span
      className={`inline-flex items-center rounded-sm border px-[7.5px] py-[5px] font-mono text-[11px] leading-[14px] tracking-[-0.2px] ${
        badge.estimated
          ? "border-warning bg-warning-container text-on-warning-container"
          : "border-outline-variant bg-surface-container-low text-on-surface-variant"
      }`}
    >
      {parts.join(" · ")}
      {estimate}
    </span>
  );
}

interface ProjectRowProps {
  project: ProjectListItem;
  onDelete: (project: ProjectListItem) => void;
}

export function ProjectRow({ project, onDelete }: ProjectRowProps) {
  const hasPenggugur = project.penggugur_open > 0;
  const variant = actionVariant(project.status);
  const finding =
    project.finding_summary ??
    (project.readiness_score === null
      ? "Belum ada hasil pemeriksaan"
      : `Skor kesiapan ${project.readiness_score}`);
  return (
    <tr className="border-b border-outline-variant last:border-0 hover:bg-surface-container-low/60">
      <td className="px-4 py-4 align-top">
        <Link
          className="relative top-px block text-[15px] font-bold leading-[22px] text-on-surface hover:text-primary"
          href={`/projects/${project.id}/ruang-kerja`}
        >
          {project.title}
        </Link>
        <div className="mt-1 flex flex-wrap items-center gap-2">
          <span className="text-[11.7px] leading-[18px] text-on-surface-variant">
            {schemeDisplayName(project)}
          </span>
          {project.document_badge ? (
            <DocumentChip
              badge={project.document_badge}
              status={project.status}
            />
          ) : (
            <span className="rounded-sm border border-outline-variant bg-surface-container-low px-2 py-0.5 text-label-sm text-on-surface-variant">
              {statusLabel(project.status)}
            </span>
          )}
        </div>
      </td>

      <td className="py-4 pl-2 pr-3.5 align-top lg:pl-4">
        <p
          className={`font-mono text-[12.5px] font-medium leading-[19px] tracking-[-0.2px] lg:leading-[21px] ${
            hasPenggugur ? "text-error" : "text-success"
          }`}
        >
          {project.penggugur_open === 0
            ? "0 wajib"
            : `${project.penggugur_open} wajib diperbaiki`}{" "}
          · {project.catatan_open} saran
        </p>
        <p className="mt-0.5 text-[11.79px] leading-[18px] text-on-surface-variant lg:leading-4">
          {finding}
        </p>
      </td>

      <td className="py-4 pl-4 pr-3 align-top">
        {project.reference_summary ? (
          <>
            <ReferenceBadge summary={project.reference_summary} />
            <p className="mt-1 whitespace-nowrap font-mono text-[11px] leading-[16px] tracking-[-0.4px] text-on-surface-variant">
              {project.reference_summary.detail}
            </p>
          </>
        ) : (
          <>
            <span className="inline-flex items-center rounded-sm border border-outline-variant bg-surface-container-low px-2 py-0.5 text-label-md text-on-surface-variant">
              Belum diperiksa
            </span>
            <p className="mt-1 whitespace-nowrap font-mono text-[11px] leading-[16px] tracking-[-0.4px] text-on-surface-variant">
              Menunggu pemeriksaan pustaka.
            </p>
          </>
        )}
      </td>

      <td className="whitespace-nowrap px-4 py-4 text-right align-top">
        <div className="flex items-center justify-end gap-2">
          <Link
            className={[
              "inline-flex items-center rounded px-3.5 py-1 text-label-md transition-colors duration-100 ease-out",
              variant === "primary"
                ? "bg-primary text-on-primary hover:bg-primary-container"
                : "border border-outline bg-surface-container-lowest text-primary hover:bg-surface-container-low",
            ].join(" ")}
            href={projectActionHref(project.id, project.status)}
          >
            {actionLabel(project.status)}
          </Link>
          <button
            aria-label={`Hapus proyek ${project.title}`}
            className="inline-flex items-center justify-center rounded-full border border-outline-variant p-1.5 text-on-surface-variant transition-colors duration-100 ease-out hover:border-error hover:bg-error-container hover:text-error"
            onClick={() => onDelete(project)}
            title="Hapus proyek"
            type="button"
          >
            <IconTrash className="size-4" />
          </button>
        </div>
      </td>
    </tr>
  );
}
