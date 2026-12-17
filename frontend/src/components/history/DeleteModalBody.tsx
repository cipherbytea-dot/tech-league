import {
  DELETE_CONFIRMATION_TEXT,
  deleteChecklist,
} from "@/lib/history/delete";
import type { HistoryData } from "@/lib/history/model";

interface DeleteModalBodyProps {
  data: HistoryData;
  checked: boolean;
  busy: boolean;
  onCheckedChange: (checked: boolean) => void;
}

export function DeleteModalBody({
  data,
  checked,
  busy,
  onCheckedChange,
}: DeleteModalBodyProps) {
  const windowLabel =
    data.retention.windowDays !== null
      ? `${data.retention.windowDays} hari`
      : "yang berlaku";
  const referenceCount =
    data.monitoring.totalJobs > 0 ? data.monitoring.totalJobs : null;
  const checklist = deleteChecklist({
    referenceCount,
    versions: data.versions.map((version) => version.version),
  });
  return (
    <>
      <p className="text-body-sm text-on-surface">
        Seluruh berkas dan riwayat pemeriksaan untuk proyek{" "}
        <strong className="font-semibold">{data.title}</strong> akan dihapus
        permanen sebelum masa simpan {windowLabel} berakhir:
      </p>
      <ul className="space-y-1 rounded-md border border-outline-variant bg-surface-container-low px-gutter-md py-3 text-body-sm text-on-surface-variant">
        {checklist.map((item) => (
          <li key={item}>· {item}</li>
        ))}
      </ul>
      <label className="flex items-start gap-2 text-body-sm text-on-surface">
        <input
          checked={checked}
          className="mt-0.5 size-4 shrink-0 accent-primary"
          disabled={busy}
          onChange={(event) => onCheckedChange(event.target.checked)}
          type="checkbox"
        />
        <span>{DELETE_CONFIRMATION_TEXT}</span>
      </label>
    </>
  );
}
