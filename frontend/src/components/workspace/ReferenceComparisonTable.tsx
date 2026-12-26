import type { ComparisonRow } from "@/lib/workspace/model";

import { TONE_TEXT } from "./tone";

interface ReferenceComparisonTableProps {
  heading: string;
  rows: ComparisonRow[];
}

export function ReferenceComparisonTable({
  heading,
  rows,
}: ReferenceComparisonTableProps) {
  return (
    <div
      aria-label={`Tabel perbandingan ${heading}`}
      className="mt-gutter-sm overflow-x-auto rounded-md border border-outline-variant focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
      role="region"
      tabIndex={0}
    >
      <table className="w-full border-collapse text-left">
        <thead className="bg-surface-container-low">
          <tr className="text-label-sm text-on-surface-variant">
            <th className="px-3 py-2 font-bold">Bagian</th>
            <th className="px-3 py-2 font-bold">Di Draf Anda</th>
            <th className="px-3 py-2 font-bold">{heading}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr
              className="border-t border-outline-variant bg-surface-container-lowest"
              key={`${row.label}-${index}`}
            >
              <td className="px-3 py-2 text-label-sm text-on-surface">
                {row.label}
              </td>
              <td className="px-3 py-2 text-body-sm text-on-surface-variant">
                {row.draft}
              </td>
              <td
                className={`px-3 py-2 text-body-sm ${TONE_TEXT[row.tone]} ${
                  row.tone === "success" ? "" : "font-bold"
                }`}
              >
                {row.source}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
