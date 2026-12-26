"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { EmptyApprovalsState } from "@/components/approvals/EmptyApprovalsState";
import { IconShield } from "@/components/icons";
import { ApiError } from "@/lib/api/client";
import { listProjects } from "@/lib/api/projects";
import type { ProjectListItem } from "@/lib/api/types";
import {
  awaitingApprovalCount,
  projectSectionHref,
  sortProjectsByUpdated,
} from "@/lib/projects/select";

export function ProjectIndex() {
  const [projects, setProjects] = useState<ProjectListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const response = await listProjects({ limit: 100 });
        if (!cancelled) {
          setProjects(sortProjectsByUpdated(response.items));
        }
      } catch (cause) {
        if (!cancelled) {
          setError(
            cause instanceof ApiError
              ? cause.message
              : "Daftar proyek gagal dimuat.",
          );
        }
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  if (error) {
    return (
      <p className="mx-auto max-w-[1280px] px-page-margin py-gutter-xl text-body-md text-error" role="alert">
        {error}
      </p>
    );
  }
  if (projects === null) {
    return (
      <p className="mx-auto max-w-[1280px] px-page-margin py-gutter-xl text-body-md text-on-surface-variant">
        Memuat daftar proyek...
      </p>
    );
  }
  if (projects.length === 0) {
    return <EmptyApprovalsState />;
  }
  const waiting = awaitingApprovalCount(projects);

  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <div className="flex flex-wrap items-center gap-2">
        <IconShield className="size-5 text-primary" />
        <h1 className="font-serif text-display-lg-mobile sm:text-display-lg">
          Persetujuan Final
        </h1>
      </div>
      <p className="mt-2 max-w-[760px] text-body-md text-on-surface-variant">
        Pilih proyek untuk membuka layar Persetujuan Final. Run baru diputuskan
        otomatis oleh sistem; {waiting} proyek menunggu keputusan warisan.
      </p>
      <ul className="mt-gutter-lg grid gap-gutter-md sm:grid-cols-2">
        {projects.map((project) => (
          <li key={project.id}>
            <Link
              className="card-surface block p-gutter-md transition-colors duration-100 ease-out hover:border-primary"
              href={projectSectionHref(project.id, "persetujuan")}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <h2 className="text-title-md text-on-surface">{project.title}</h2>
                {project.awaiting_approval ? (
                  <span className="rounded-sm border border-warning bg-warning-container px-2 py-1 text-label-sm text-on-warning-container">
                    Menunggu persetujuan
                  </span>
                ) : null}
              </div>
              <p className="mt-1 text-body-sm text-on-surface-variant">
                {project.scheme_name || project.institution}
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
