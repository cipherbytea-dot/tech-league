import type { ReactNode } from "react";

import type { ProjectDetail } from "@/lib/api/types";
import { documentVersionLabel } from "@/lib/tracking/labels";

interface ProjectHeadingProps {
  project: ProjectDetail;
  badge?: ReactNode;
  actions?: ReactNode;
}

export function ProjectHeading({
  project,
  badge,
  actions,
}: ProjectHeadingProps) {
  const draft = project.documents.find((document) => document.kind === "draft");

  return (
    <div className="flex flex-col gap-gutter-md lg:flex-row lg:items-end lg:justify-between">
      <div className="min-w-0">
        {badge ? <div className="mb-2">{badge}</div> : null}
        <div className="mt-1 flex flex-wrap items-center gap-2">
          <span className="rounded-sm border border-outline-variant bg-surface-container-low px-2 py-0.5 font-mono text-mono-sm text-on-surface-variant">
            {draft ? documentVersionLabel(draft) : "Draf belum diunggah"}
          </span>
        </div>
        <h1 className="mt-gutter-sm max-w-[820px] font-serif text-display-lg-mobile sm:text-display-lg">
          {project.title}
        </h1>
      </div>
      {actions ? (
        <div className="flex shrink-0 flex-wrap items-center gap-gutter-sm">
          {actions}
        </div>
      ) : null}
    </div>
  );
}
