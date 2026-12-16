import Link from "next/link";

import { IconArrowLeft } from "@/components/icons";
import { versionChipText } from "@/lib/approvals/format";
import {
  approvalSubtitle,
  type ApprovalGateData,
} from "@/lib/approvals/model";
import { deadlineTone, formatDeadline } from "@/lib/tracking/format";

interface ApprovalHeadingProps {
  data: ApprovalGateData;
  projectId: string;
}

const DEADLINE_CLASSES = {
  neutral: "text-on-surface-variant",
  warning: "text-warning",
  error: "text-error",
} as const;

export function ApprovalHeading({ data, projectId }: ApprovalHeadingProps) {
  const tone = deadlineTone(data.daysRemaining);

  return (
    <div className="flex flex-col gap-gutter-md lg:flex-row lg:items-end lg:justify-between">
      <div className="min-w-0">
        <p className="text-body-sm text-on-surface-variant">{data.schemeName}</p>
        <div className="mt-1 flex flex-wrap items-center gap-2">
          <span className="rounded-sm border border-outline-variant bg-surface-container-low px-2 py-0.5 font-mono text-mono-sm text-on-surface-variant">
            {versionChipText(data.draftVersion, data.nextVersion, data.draftFormat)}
          </span>
          <span
            className={`font-mono text-mono-sm tabular-nums ${DEADLINE_CLASSES[tone]}`}
          >
            {formatDeadline(data.daysRemaining)}
          </span>
        </div>
        <h1 className="mt-gutter-sm font-serif text-display-lg-mobile sm:text-display-lg">
          Persetujuan Sebelum Pengiriman
        </h1>
        <p className="mt-gutter-sm max-w-[760px] text-body-md text-on-surface-variant">
          {approvalSubtitle(data)}
        </p>
      </div>
      <Link
        className="inline-flex shrink-0 items-center justify-center gap-2 self-start rounded-full border border-outline-variant px-5 py-2 text-label-lg text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low lg:self-auto"
        href={`/projects/${projectId}/ruang-kerja`}
      >
        <IconArrowLeft className="size-4" />
        Kembali ke Ruang Kerja
      </Link>
    </div>
  );
}
