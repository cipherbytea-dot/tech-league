"use client";

import { useState } from "react";

import type { ApprovalActionResult, ApprovalData } from "@/lib/approvals/model";
import { validateEndorsementUpload } from "@/lib/approvals/validation";

import { ApprovalModal } from "./ApprovalModal";
import { EndorsementForm } from "./EndorsementForm";

interface EndorsementDialogProps {
  data: ApprovalData;
  onClose: () => void;
  onSubmit: (file: File, note: string) => Promise<ApprovalActionResult>;
}

export function EndorsementDialog({
  data,
  onClose,
  onSubmit,
}: EndorsementDialogProps) {
  const [file, setFile] = useState<File | null>(null);
  const [note, setNote] = useState(data.endorsement.note ?? "");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit() {
    const validation = validateEndorsementUpload(
      file ? { name: file.name, size: file.size } : null,
      note,
    );
    if (!validation.ok) {
      setError(validation.error);
      return;
    }
    if (!file) {
      return;
    }
    setSubmitting(true);
    setError(null);
    const result = await onSubmit(file, note);
    setSubmitting(false);
    if (!result.ok) {
      setError(result.error);
      return;
    }
    onClose();
  }

  return (
    <ApprovalModal
      footer={
        <>
          <button
            className="rounded-full border border-outline-variant bg-surface-container-lowest px-5 py-2 text-label-md text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container-low"
            onClick={onClose}
            type="button"
          >
            Batal
          </button>
          <button
            className="rounded-full bg-primary px-5 py-2 text-label-md text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
            disabled={submitting}
            onClick={() => {
              void handleSubmit();
            }}
            type="button"
          >
            {submitting ? "Mengunggah..." : "Simpan & Lampirkan"}
          </button>
        </>
      }
      onClose={onClose}
      subtitle="Opsional: lampirkan halaman pengesahan bertanda tangan Ketua LPPM sebagai berkas terpisah."
      title="Unggah PDF Pengesahan & Catatan"
      titleId="endorsement-dialog-title"
    >
      <EndorsementForm
        error={error}
        file={file}
        nextVersion={data.nextVersion}
        note={note}
        onFileChange={(next) => {
          setFile(next);
          setError(null);
        }}
        onNoteChange={setNote}
      />
    </ApprovalModal>
  );
}
