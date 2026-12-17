import type { AppendixChangeRow } from "@/lib/history/model";

interface AppendixChangesProps {
  changes: AppendixChangeRow[];
}

export function AppendixChanges({ changes }: AppendixChangesProps) {
  return (
    <section className="mt-5">
      <h3 className="font-serif text-title-md font-semibold text-on-surface">
        2. Daftar Perbaikan yang Disetujui
      </h3>
      {changes.length === 0 ? (
        <p className="mt-2 rounded-md border border-outline-variant px-3 py-2 text-body-sm text-on-surface-variant">
          Belum ada rincian perbaikan yang dapat dimuat dari server.
        </p>
      ) : (
        <div className="mt-2 overflow-x-auto rounded-md border border-outline-variant">
          <table className="w-full border-collapse text-left text-body-sm">
            <thead className="bg-surface-container-low text-label-md text-on-surface-variant">
              <tr>
                <th className="px-3 py-2 font-semibold">Butir</th>
                <th className="px-3 py-2 font-semibold">Sebelum</th>
                <th className="px-3 py-2 font-semibold">Sesudah</th>
              </tr>
            </thead>
            <tbody>
              {changes.map((row) => (
                <tr className="border-t border-outline-variant" key={row.label}>
                  <td className="px-3 py-2 font-semibold text-on-surface">
                    {row.label}
                  </td>
                  <td className="px-3 py-2 font-mono text-mono-sm text-error">
                    {row.before}
                  </td>
                  <td className="px-3 py-2 font-mono text-mono-sm text-success">
                    {row.after}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
