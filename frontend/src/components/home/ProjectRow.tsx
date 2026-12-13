import Link from "next/link";

import type { ProjectListItem } from "@/lib/api/types";
import {
  actionLabel,
  deadlineCountdown,
  deadlineDate,
  statusLabel,
} from "@/lib/home/summary";

export function ProjectRow({ project }: { project: ProjectListItem }) {
  const hasPenggugur = project.penggugur_open > 0;
  const submitted = project.status === "submitted";
  const score =
    project.readiness_score === null
      ? "Belum diperiksa"
      : `Skor kesiapan ${project.readiness_score}`;

  return (
    <tr className="border-b border-outline-variant last:border-0 hover:bg-surface-container-low/60">
      <td className="max-w-[360px] px-4 py-4 align-top">
        <Link
          className="font-serif text-title-md text-on-surface hover:text-primary"
          href={`/projects/${project.id}/ruang-kerja`}
        >
          {project.title}
        </Link>
        <div className="mt-1 flex flex-wrap items-center gap-2">
          <span className="text-body-sm text-on-surface-variant">
            {project.scheme_name}
          </span>
          <span className="rounded-sm border border-outline-variant bg-surface-container-low px-2 py-0.5 text-label-sm text-on-surface-variant">
            {statusLabel(project.status)}
          </span>
        </div>
      </td>

      <td className="px-4 py-4 align-top">
        <p
          className={`text-body-md font-bold tabular-nums ${
            hasPenggugur ? "text-error" : "text-success"
          }`}
        >
          {project.penggugur_open} wajib diperbaiki · {project.catatan_open}{" "}
          saran
        </p>
        <p className="mt-0.5 text-body-sm text-on-surface-variant">{score}</p>
      </td>

      <td className="px-4 py-4 align-top">
        <span className="inline-flex items-center rounded-sm border border-outline-variant bg-surface-container-low px-2 py-1 text-label-md text-on-surface-variant">
          Belum diperiksa
        </span>
        <p className="mt-1 text-body-sm text-on-surface-variant">
          Menunggu pemeriksaan pustaka.
        </p>
      </td>

      <td className="whitespace-nowrap px-4 py-4 align-top">
        <p className="font-mono text-mono-md text-on-surface">
          {deadlineDate(project.deadline_label)}
        </p>
        <p
          className={`mt-1 font-mono text-mono-sm tabular-nums ${
            submitted
              ? "text-on-surface-variant"
              : project.days_remaining_wib <= 14
                ? "text-error"
                : "text-on-surface-variant"
          }`}
        >
          {submitted
            ? "Sudah dikirim"
            : deadlineCountdown(project.days_remaining_wib)}
        </p>
      </td>

      <td className="whitespace-nowrap px-4 py-4 text-right align-top">
        <Link
          className="inline-flex items-center rounded-full bg-primary px-4 py-2 text-label-md text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
          href={`/projects/${project.id}/ruang-kerja`}
        >
          {actionLabel(project.status)}
        </Link>
      </td>
    </tr>
  );
}
