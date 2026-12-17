import type { AuditEntryView } from "@/lib/history/model";

interface AuditTableProps {
  entries: AuditEntryView[];
}

export function AuditTable({ entries }: AuditTableProps) {
  if (entries.length === 0) {
    return (
      <div className="card-surface mt-gutter-md p-gutter-lg text-body-sm text-on-surface-variant">
        Belum ada aktivitas tercatat.
      </div>
    );
  }
  return (
    <div className="mt-gutter-md overflow-hidden rounded-lg border border-outline-variant bg-surface-container-lowest">
      <table className="hidden w-full border-collapse text-left md:table">
        <thead className="bg-surface-container-low">
          <tr className="text-label-md text-on-surface-variant">
            <th className="w-[190px] px-4 py-3 font-semibold">Waktu</th>
            <th className="w-[230px] px-4 py-3 font-semibold">Pelaku</th>
            <th className="px-4 py-3 font-semibold">Tindakan</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => (
            <tr className="border-t border-outline-variant" key={entry.id}>
              <td className="px-4 py-3 font-mono text-mono-sm text-on-surface-variant">
                {entry.timeLabel}
              </td>
              <td className="px-4 py-3 text-body-sm text-on-surface">
                {entry.actorLabel}
              </td>
              <td className="px-4 py-3 text-body-sm text-on-surface">
                {entry.actionLabel}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <ul className="md:hidden">
        {entries.map((entry) => (
          <li
            className="border-t border-outline-variant px-4 py-3 first:border-t-0"
            key={entry.id}
          >
            <p className="font-mono text-mono-sm text-on-surface-variant">
              {entry.timeLabel}
            </p>
            <p className="mt-1 text-body-sm font-semibold text-on-surface">
              {entry.actorLabel}
            </p>
            <p className="mt-0.5 text-body-sm text-on-surface-variant">
              {entry.actionLabel}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
