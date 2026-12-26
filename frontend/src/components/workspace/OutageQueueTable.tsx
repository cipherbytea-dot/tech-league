import { IconClock } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { ReferenceView } from "@/lib/workspace/model";
import {
  OUTAGE_STATUS_NOTE,
  REFERENCE_CHAIN_LABEL,
  outageRowIdentifier,
  outageTableTitle,
} from "@/lib/workspace/outages";
import { referenceDisplayTitle } from "@/lib/workspace/references";

interface OutageQueueTableProps {
  views: ReferenceView[];
  total: number;
}

export function OutageQueueTable({ views, total }: OutageQueueTableProps) {
  return (
    <section className="card-surface overflow-hidden">
      <div className="flex flex-col gap-1 border-b border-outline-variant px-gutter-md py-gutter-md sm:flex-row sm:items-baseline sm:justify-between">
        <h2 className="font-serif text-title-lg text-on-surface">
          {outageTableTitle(total)}
        </h2>
        <p className="font-mono text-mono-sm text-on-surface-variant">
          {OUTAGE_STATUS_NOTE}
        </p>
      </div>
      <div
        aria-label={outageTableTitle(total)}
        className="max-h-48 overflow-auto focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
        role="region"
        tabIndex={0}
      >
        <table className="w-full table-fixed border-collapse text-left">
          <colgroup>
            <col className="w-1/2" />
            <col className="w-1/4" />
            <col className="w-1/4" />
          </colgroup>
          <thead className="sticky top-0 bg-surface-container-low text-label-sm text-on-surface-variant">
            <tr>
              <th className="px-gutter-md py-2 font-bold">Rujukan</th>
              <th className="px-gutter-md py-2 font-bold">Jalur Cek</th>
              <th className="px-gutter-md py-2 font-bold">Status</th>
            </tr>
          </thead>
          <tbody>
            {views.map((view) => (
              <tr
                className="border-t border-outline-variant bg-surface-container-lowest"
                key={view.reference.id}
              >
                <td className="px-gutter-md py-2 align-top">
                  <p className="text-label-sm text-on-surface">
                    #{view.number} {referenceDisplayTitle(view.reference)}
                  </p>
                  <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
                    {outageRowIdentifier(view)}
                  </p>
                </td>
                <td className="px-gutter-md py-2 align-top font-mono text-mono-sm text-on-surface-variant">
                  {REFERENCE_CHAIN_LABEL}
                </td>
                <td className="px-gutter-md py-2 align-top">
                  <StatusBadge
                    className="px-2 py-0.5 text-label-sm"
                    tone="warning"
                  >
                    <IconClock className="size-3" />
                    Menunggu Cek Ulang
                  </StatusBadge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
