import Link from "next/link";

import { IconArrowLeft } from "@/components/icons";
import { ProjectSelect } from "@/components/projects/ProjectSelect";
import { versionChipText } from "@/lib/approvals/format";
import {
  approvalSubtitle,
  type ApprovalData,
} from "@/lib/approvals/model";

interface ApprovalHeadingProps {
  data: ApprovalData;
  projectId: string;
}

export function ApprovalHeading({ data, projectId }: ApprovalHeadingProps) {
  return (
    <div className="flex flex-col gap-gutter-md lg:flex-row lg:items-end lg:justify-between">
      <div className="min-w-0">
        {data.schemeName.trim() ? (
          <p className="text-body-sm text-on-surface-variant">
            {data.schemeName}
          </p>
        ) : null}
        <div className="mt-1 flex flex-wrap items-center gap-2">
          <span className="rounded-sm border border-outline-variant bg-surface-container-low px-2 py-0.5 font-mono text-mono-sm text-on-surface-variant">
            {versionChipText(data.draftVersion, data.nextVersion, data.draftFormat)}
          </span>
        </div>
        <h1 className="mt-gutter-sm font-serif text-display-lg-mobile sm:text-display-lg">
          Persetujuan Final
        </h1>
        <p className="mt-gutter-sm max-w-[760px] text-body-md text-on-surface-variant">
          {approvalSubtitle(data)}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-3 self-start lg:self-auto">
        <ProjectSelect currentProjectId={projectId} section="persetujuan" />
        <Link
          className="inline-flex shrink-0 items-center justify-center gap-2 rounded-full border border-outline-variant px-5 py-2 text-label-lg text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
          href={`/projects/${projectId}/ruang-kerja`}
        >
          <IconArrowLeft className="size-4" />
          Kembali ke Ruang Kerja
        </Link>
      </div>
    </div>
  );
}
