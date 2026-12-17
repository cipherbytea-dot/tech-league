import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { MonitoringRow } from "@/lib/history/model";

interface MonitoringTableProps {
  rows: MonitoringRow[];
  emptyMessage: string | null;
}

function MobileRow({ row }: { row: MonitoringRow }) {
  return (
    <li className="border-t border-outline-variant px-4 py-3 first:border-t-0">
      <p className="text-body-sm font-semibold text-on-surface">{row.citation}</p>
      <p className="mt-0.5 font-mono text-mono-sm text-on-surface-variant">
        {row.detail}
      </p>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <StatusBadge tone={row.statusTone}>{row.statusLabel}</StatusBadge>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {row.source}
        </span>
      </div>
      <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
        {row.lastCheckedLabel}
      </p>
    </li>
  );
}

export function MonitoringTable({ rows, emptyMessage }: MonitoringTableProps) {
  if (rows.length === 0) {
    return (
      <div className="card-surface mt-gutter-md p-gutter-lg text-body-sm text-on-surface-variant">
        {emptyMessage ?? "Belum ada rujukan yang dipantau."}
      </div>
    );
  }
  return (
    <div className="mt-gutter-md overflow-hidden rounded-lg border border-outline-variant bg-surface-container-lowest">
      <table className="hidden w-full border-collapse text-left md:table">
        <thead className="bg-surface-container-low">
          <tr className="text-label-md text-on-surface-variant">
            <th className="px-4 py-3 font-semibold">Rujukan</th>
            <th className="px-4 py-3 font-semibold">Sumber Cek</th>
            <th className="px-4 py-3 font-semibold">Status Terbaru</th>
            <th className="px-4 py-3 font-semibold">Terakhir Dicek</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              className="border-t border-outline-variant align-top"
              key={row.referenceId}
            >
              <td className="px-4 py-3">
                <p className="text-body-sm font-semibold text-on-surface">
                  {row.citation}
                </p>
                <p className="mt-0.5 font-mono text-mono-sm text-on-surface-variant">
                  {row.detail}
                </p>
              </td>
              <td className="px-4 py-3 font-mono text-mono-sm text-on-surface-variant">
                {row.source}
              </td>
              <td className="px-4 py-3">
                <StatusBadge tone={row.statusTone}>{row.statusLabel}</StatusBadge>
              </td>
              <td className="px-4 py-3 font-mono text-mono-sm text-on-surface-variant">
                {row.lastCheckedLabel}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <ul className="md:hidden">
        {rows.map((row) => (
          <MobileRow key={row.referenceId} row={row} />
        ))}
      </ul>
    </div>
  );
}
