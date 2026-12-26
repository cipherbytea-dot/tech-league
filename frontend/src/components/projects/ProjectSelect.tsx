"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { listProjects } from "@/lib/api/projects";
import type { ProjectListItem } from "@/lib/api/types";
import {
  projectOptionLabel,
  projectSectionHref,
  sortProjectsByUpdated,
  type ProjectSection,
} from "@/lib/projects/select";

interface ProjectSelectProps {
  currentProjectId: string;
  section: ProjectSection;
}

export function ProjectSelect({
  currentProjectId,
  section,
}: ProjectSelectProps) {
  const router = useRouter();
  const [projects, setProjects] = useState<ProjectListItem[]>([]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const response = await listProjects({ limit: 100 });
        if (!cancelled) {
          setProjects(sortProjectsByUpdated(response.items));
        }
      } catch {
        // Pemilih bersifat tambahan; kegagalan daftar tidak memblokir layar.
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  if (projects.length === 0) {
    return null;
  }

  return (
    <label className="flex min-w-0 items-center gap-2 text-label-sm text-on-surface-variant">
      <span className="shrink-0">Proyek</span>
      <select
        className="min-w-0 max-w-[320px] truncate rounded-md border border-outline-variant bg-surface-container-lowest px-2 py-1.5 text-body-sm text-on-surface"
        onChange={(event) => {
          router.push(projectSectionHref(event.target.value, section));
        }}
        value={currentProjectId}
      >
        {projects.map((project) => (
          <option key={project.id} value={project.id}>
            {projectOptionLabel(project)}
          </option>
        ))}
      </select>
    </label>
  );
}
