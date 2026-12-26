import Link from "next/link";
import { useMemo } from "react";

import { Pagination } from "@/components/common/Pagination";
import { IconArrowLeft, IconDownload } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import { formatDateTimeWib } from "@/lib/history/format";
import type { VersionProgress } from "@/lib/history/progress";
import { usePagination } from "@/lib/usePagination";

interface VersionTimelineProps {
  projectId: string;
  progress: VersionProgress[];
}

function formatLabel(format: "docx" | "pdf" | null): string {
  if (format === "pdf") {
    return "PDF";
  }
  if (format === "docx") {
    return "Word";
  }
  return "Berkas";
}

export function VersionTimeline({ projectId, progress }: VersionTimelineProps) {
  const versions = useMemo(() => [...progress].reverse(), [progress]);
  const versionsKey = versions.map((item) => item.run.id).join("|");
  const pager = usePagination(versions, versionsKey);

  return (
    <section aria-labelledby="version-timeline-title">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2
          className="font-serif text-headline-md text-on-surface"
          id="version-timeline-title"
        >
          Linimasa Versi Proposal (v1 – v3)
        </h2>
        <p className="font-mono text-mono-sm tabular-nums text-on-surface-variant">
          {versions.length} versi tersimpan
        </p>
      </div>
      <div className="mt-gutter-md space-y-gutter-md">
        {pager.items.map((item) => {
          const run = item.run;
          const version = run.version_label ?? "Tanpa label";
          const latest = run.is_final;
          return (
            <article
              className={`card-surface p-gutter-md ${
                latest ? "border-success bg-success-container/20" : ""
              }`}
              key={run.id}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-serif text-title-md text-on-surface">
                      {version} · {latest ? "Berkas Final Disahkan" : "Pemeriksaan"}
                    </h3>
                    <StatusBadge tone={latest ? "success" : "neutral"}>
                      {latest ? "Final" : formatLabel(run.document_format)}
                    </StatusBadge>
                  </div>
                  <p className="mt-1 font-mono text-mono-sm tabular-nums text-on-surface-variant">
                    {formatDateTimeWib(run.created_at)}
                  </p>
                </div>
                {run.revision_id ? (
                  <Link
                    className="inline-flex items-center gap-1.5 rounded-full border border-outline-variant px-3 py-1.5 text-label-md text-primary hover:bg-surface-container-low"
                    href={`/projects/${projectId}/riwayat/bandingkan?revision=${run.revision_id}`}
                  >
                    <IconArrowLeft className="size-3.5 rotate-180" />
                    Bandingkan versi
                  </Link>
                ) : null}
              </div>
              <p className="mt-3 break-all font-mono text-mono-sm text-on-surface-variant">
                <IconDownload className="mr-1 inline size-3.5" />
                {run.filename ?? "Nama berkas tidak tersedia"}
              </p>
              <p className="mt-2 text-body-sm tabular-nums text-on-surface-variant">
                {run.finding_count} temuan terbuka · {item.fixedFromBaseline} perbaikan
                sejak versi awal · {item.progressPercent}% isu awal tertangani
              </p>
              <div className="mt-3 h-1 overflow-hidden rounded-full bg-surface-container">
                <div
                  aria-hidden="true"
                  className="h-full bg-success"
                  style={{ width: `${item.progressPercent}%` }}
                />
              </div>
            </article>
          );
        })}
      </div>
      <Pagination
        end={pager.end}
        label="Paginasi linimasa versi"
        onPageChange={pager.setPage}
        page={pager.page}
        pageCount={pager.pageCount}
        start={pager.start}
        total={pager.total}
      />
    </section>
  );
}
