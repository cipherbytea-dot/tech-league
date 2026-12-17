import type { RefObject } from "react";

interface DeleteProjectDetailsProps {
  projectTitle: string;
  confirmed: boolean;
  disabled: boolean;
  checkboxRef: RefObject<HTMLInputElement | null>;
  onConfirmedChange: (confirmed: boolean) => void;
}

export function DeleteProjectDetails({
  projectTitle,
  confirmed,
  disabled,
  checkboxRef,
  onConfirmedChange,
}: DeleteProjectDetailsProps) {
  return (
    <div className="space-y-4 px-5 py-4">
      <p className="text-body-sm text-on-surface-variant">
        Seluruh berkas dan riwayat pemeriksaan untuk proyek{" "}
        <strong className="text-on-surface">{projectTitle}</strong> akan dihapus
        permanen setelah persetujuan penghapusan di dialog ini.
      </p>
      <ul className="space-y-1 rounded-md border border-outline-variant bg-surface-container-low p-3 text-body-sm text-on-surface-variant">
        <li>• Draft proposal v1, v2, dan v3</li>
        <li>• Hasil pemeriksaan dan lampiran audit</li>
        <li>• Riwayat aktivitas dan pemantauan pustaka</li>
      </ul>
      <label
        className="flex cursor-pointer items-start gap-2 text-body-sm text-on-surface"
        htmlFor="delete-project-confirm"
      >
        <input
          checked={confirmed}
          className="mt-1 size-4 accent-primary"
          disabled={disabled}
          id="delete-project-confirm"
          onChange={(event) => onConfirmedChange(event.target.checked)}
          ref={checkboxRef}
          type="checkbox"
        />
        <span>
          Saya memahami penghapusan ini permanen dan tidak dapat dipulihkan.
        </span>
      </label>
    </div>
  );
}
