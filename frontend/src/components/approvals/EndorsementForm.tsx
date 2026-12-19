import { IconDocument } from "@/components/icons";
import { formatFileSize } from "@/lib/approvals/format";

interface EndorsementFormProps {
  file: File | null;
  note: string;
  nextVersion: string;
  error: string | null;
  onFileChange: (file: File | null) => void;
  onNoteChange: (note: string) => void;
}

export function EndorsementForm({
  file,
  note,
  nextVersion,
  error,
  onFileChange,
  onNoteChange,
}: EndorsementFormProps) {
  return (
    <>
      <div>
        <label
          className="block text-label-md text-on-surface"
          htmlFor="endorsement-file"
        >
          Berkas Halaman Pengesahan (PDF)
        </label>
        <input
          accept=".pdf,application/pdf"
          className="sr-only"
          id="endorsement-file"
          onChange={(event) => onFileChange(event.target.files?.[0] ?? null)}
          type="file"
        />
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3 rounded-md border border-dashed border-outline-variant bg-surface-container-low px-4 py-3">
          <div className="flex min-w-0 items-center gap-2">
            <IconDocument className="size-5 shrink-0 text-primary" />
            {file ? (
              <div className="min-w-0">
                <p className="break-words text-label-md text-on-surface">
                  {file.name}
                </p>
                <p className="font-mono text-mono-sm text-success">
                  {formatFileSize(file.size)} · Siap dilampirkan ke{" "}
                  {nextVersion}
                </p>
              </div>
            ) : (
              <p className="text-body-sm text-on-surface-variant">
                Belum ada berkas PDF dipilih.
              </p>
            )}
          </div>
          <label
            className="shrink-0 cursor-pointer rounded-full border border-outline-variant bg-surface-container-lowest px-4 py-1.5 text-label-sm text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container-low"
            htmlFor="endorsement-file"
          >
            {file ? "Ganti PDF" : "Pilih PDF"}
          </label>
        </div>
      </div>

      <div>
        <label
          className="block text-label-md text-on-surface"
          htmlFor="endorsement-note"
        >
          Catatan untuk berkas pengesahan
        </label>
        <textarea
          className="mt-1 min-h-24 w-full resize-y rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-2 text-body-md text-on-surface focus:border-primary focus:outline-none"
          id="endorsement-note"
          onChange={(event) => onNoteChange(event.target.value)}
          placeholder="Contoh: halaman pengesahan sudah ditandatangani Ketua LPPM."
          rows={4}
          value={note}
        />
      </div>

      {error ? (
        <p
          className="rounded-md border border-error bg-error-container px-3 py-2 text-body-sm text-on-error-container"
          role="alert"
        >
          {error}
        </p>
      ) : null}
    </>
  );
}
