import { IconTrash } from "@/components/icons";
import type { AuditEntryView } from "@/lib/history/model";

import { AuditTable } from "./AuditTable";

interface AuditSectionProps {
  entries: AuditEntryView[];
  notice: string | null;
  canManage: boolean;
  onOpenDelete: () => void;
}

export function AuditSection({
  entries,
  notice,
  canManage,
  onOpenDelete,
}: AuditSectionProps) {
  return (
    <section className="mt-gutter-xl">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <h2 className="font-serif text-headline-sm">
            Jejak Pemeriksaan &amp; Aktivitas
          </h2>
          <p className="mt-1 max-w-[760px] text-body-sm text-on-surface-variant">
            Catatan aktivitas hanya menyimpan waktu, pelaku, dan ringkasan
            tindakan tanpa menyimpan isi naskah mentah.
          </p>
        </div>
        {canManage ? (
          <button
            className="inline-flex shrink-0 items-center justify-center gap-2 self-start rounded-md border border-error px-3 py-1.5 text-label-md text-error transition-colors duration-100 ease-out hover:bg-error-container sm:self-auto"
            onClick={onOpenDelete}
            type="button"
          >
            <IconTrash className="size-4" />
            Hapus Data Proyek Sekarang
          </button>
        ) : null}
      </div>
      {notice && entries.length > 0 ? (
        <p className="mt-gutter-md text-body-sm text-on-surface-variant">{notice}</p>
      ) : null}
      {entries.length === 0 && notice ? (
        <p className="mt-gutter-md rounded-md border border-outline-variant bg-surface-container-low px-gutter-md py-3 text-body-sm text-on-surface-variant">
          {notice}
        </p>
      ) : null}
      <AuditTable entries={entries} />
    </section>
  );
}
