import type { FormEvent, RefObject } from "react";

import { REVISION_STORAGE_NOTE } from "@/lib/workspace/revision";

interface MarkRevisionFormProps {
  note: string;
  noteRef?: RefObject<HTMLTextAreaElement | null>;
  includeChecklist: boolean;
  onNoteChange: (value: string) => void;
  onIncludeChecklistChange: (checked: boolean) => void;
  onCancel: () => void;
  onSave: () => void;
}

export function MarkRevisionForm({
  note,
  noteRef,
  includeChecklist,
  onNoteChange,
  onIncludeChecklistChange,
  onCancel,
  onSave,
}: MarkRevisionFormProps) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave();
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="space-y-gutter-sm px-gutter-lg py-gutter-md">
        <label
          className="block text-label-sm text-on-surface"
          htmlFor="revision-note"
        >
          Catatan perbaikan untuk tim
        </label>
        <textarea
          className="min-h-24 w-full resize-y rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-2 text-body-md text-on-surface focus:border-primary focus:outline-none"
          id="revision-note"
          onChange={(event) => onNoteChange(event.target.value)}
          ref={noteRef}
          rows={4}
          value={note}
        />
        <label className="flex items-center gap-2 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2 text-body-sm text-on-surface">
          <input
            checked={includeChecklist}
            className="size-4 accent-primary"
            onChange={(event) =>
              onIncludeChecklistChange(event.target.checked)
            }
            type="checkbox"
          />
          Masukkan ke daftar periksa halaman Persetujuan sebelum dikirim
        </label>
        <p className="text-body-sm text-on-surface-variant">
          {REVISION_STORAGE_NOTE}
        </p>
      </div>
      <div className="flex flex-col-reverse gap-gutter-sm border-t border-outline-variant bg-surface-container-low px-gutter-lg py-gutter-md sm:flex-row sm:justify-end">
        <button
          className="rounded-sm border border-outline-variant bg-surface-container-lowest px-4 py-2 text-label-md text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container-low"
          onClick={onCancel}
          type="button"
        >
          Batal
        </button>
        <button
          className="rounded-sm bg-primary px-4 py-2 text-label-md text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
          disabled={note.trim().length === 0}
          type="submit"
        >
          Simpan Tanda Revisi
        </button>
      </div>
    </form>
  );
}
