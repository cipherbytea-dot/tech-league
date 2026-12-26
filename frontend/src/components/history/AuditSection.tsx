import { Pagination } from "@/components/common/Pagination";
import { IconPlaylistRemove } from "@/components/icons";
import { auditTargetLabel, type AuditSummary } from "@/lib/history/audit";
import { formatDateTimeWib } from "@/lib/history/format";
import { usePagination } from "@/lib/usePagination";

interface AuditSectionProps {
  entries: AuditSummary[];
  canDelete: boolean;
  onDelete: () => void;
}

export function AuditSection({
  entries,
  canDelete,
  onDelete,
}: AuditSectionProps) {
  const entriesKey = entries.map((entry) => entry.id).join("|");
  const pager = usePagination(entries, entriesKey);

  return (
    <section aria-labelledby="audit-title">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2
            className="font-serif text-headline-md text-on-surface"
            id="audit-title"
          >
            Jejak Pemeriksaan & Aktivitas
          </h2>
          <p className="mt-1 max-w-3xl text-body-sm text-on-surface-variant">
            Catatan aktivitas hanya memuat waktu, pelaku, dan ringkasan langkah pemeriksaan.
          </p>
        </div>
        {canDelete ? (
          <button
            className="inline-flex items-center gap-2 rounded-full border border-error bg-surface-container-lowest px-4 py-1.5 text-label-md text-error transition-colors duration-100 ease-out hover:bg-error-container/40"
            onClick={onDelete}
            type="button"
          >
            <IconPlaylistRemove className="size-4" />
            Hapus Data Proyek Sekarang
          </button>
        ) : null}
      </div>

      <div className="mt-gutter-md hidden overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest md:block">
        <table className="w-full table-fixed text-left">
          <thead className="border-b border-outline-variant bg-surface-container-low text-label-sm text-on-surface-variant">
            <tr>
              <th className="w-[24%] px-3 py-2">Waktu</th>
              <th className="w-[22%] px-3 py-2">Pelaku</th>
              <th className="w-[38%] px-3 py-2">Aktivitas</th>
              <th className="w-[16%] px-3 py-2">Target</th>
            </tr>
          </thead>
          <tbody>
            {pager.items.map((entry) => (
              <tr className="border-b border-outline-variant last:border-0" key={entry.id}>
                <td className="px-3 py-3 font-mono text-mono-sm tabular-nums">{formatDateTimeWib(entry.createdAt)}</td>
                <td className="px-3 py-3 text-body-sm">{entry.actorName}</td>
                <td className="px-3 py-3 text-body-sm">{entry.summary}</td>
                <td className="px-3 py-3 text-body-sm">{auditTargetLabel(entry.targetType)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-gutter-md grid grid-cols-1 gap-3 md:hidden">
        {pager.items.map((entry) => (
          <article className="card-surface p-gutter-md" key={entry.id}>
            <p className="font-mono text-mono-sm tabular-nums text-on-surface-variant">
              {formatDateTimeWib(entry.createdAt)}
            </p>
            <p className="mt-2 text-label-md text-on-surface">{entry.actorName}</p>
            <p className="mt-1 text-body-sm text-on-surface-variant">{entry.summary}</p>
            <p className="mt-2 text-label-sm text-on-surface-variant">
              Target: {auditTargetLabel(entry.targetType)}
            </p>
          </article>
        ))}
      </div>
      <Pagination
        end={pager.end}
        label="Paginasi jejak pemeriksaan"
        onPageChange={pager.setPage}
        page={pager.page}
        pageCount={pager.pageCount}
        start={pager.start}
        total={pager.total}
      />
    </section>
  );
}
