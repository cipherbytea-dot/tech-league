import { StatusBadge } from "@/components/tracking/StatusBadge";
import { formatDateTimeWib } from "@/lib/history/format";
import type { MonitoringReferenceRow } from "@/lib/history/monitoring";

interface MonitoringTableProps {
  rows: MonitoringReferenceRow[];
}

export function MonitoringTable({ rows }: MonitoringTableProps) {
  return (
    <div className="mt-gutter-md hidden overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest md:block">
      <table className="w-full table-fixed text-left">
        <thead className="border-b border-outline-variant bg-surface-container-low text-label-sm text-on-surface-variant">
          <tr>
            <th className="w-[38%] px-3 py-2">Rujukan</th>
            <th className="w-[16%] px-3 py-2">Sumber Cek</th>
            <th className="w-[16%] px-3 py-2">Status Terakhir</th>
            <th className="w-[18%] px-3 py-2">Diperiksa</th>
            <th className="w-[12%] px-3 py-2">Jadwal</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr className="border-b border-outline-variant last:border-0" key={row.job.reference_id}>
              <td className="px-3 py-3">
                <p className="break-words text-label-md text-on-surface">{row.title}</p>
                {row.doi ? (
                  <p className="mt-1 break-all font-mono text-mono-sm text-on-surface-variant">
                    {row.doi}
                  </p>
                ) : null}
              </td>
              <td className="px-3 py-3 text-body-sm">{row.source}</td>
              <td className="px-3 py-3">
                <StatusBadge showDot tone={row.statusTone}>
                  {row.statusLabel}
                </StatusBadge>
              </td>
              <td className="px-3 py-3 font-mono text-mono-sm tabular-nums">
                {formatDateTimeWib(row.job.last_run_at)}
              </td>
              <td className="px-3 py-3 font-mono text-mono-sm tabular-nums">
                {formatDateTimeWib(row.job.next_run_at)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
