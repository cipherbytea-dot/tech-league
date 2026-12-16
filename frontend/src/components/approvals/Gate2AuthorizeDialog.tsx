"use client";

import { useState } from "react";

import {
  gate2DialogSummary,
  type ApprovalGateData,
  type GateActionResult,
} from "@/lib/approvals/model";
import { NOTE_MAX_CHARS } from "@/lib/approvals/validation";

import { ApprovalModal } from "./ApprovalModal";
import { Gate2SummaryBox } from "./Gate2SummaryBox";

interface Gate2AuthorizeDialogProps {
  data: ApprovalGateData;
  onClose: () => void;
  onSubmit: (note: string) => Promise<GateActionResult>;
}

export function Gate2AuthorizeDialog({
  data,
  onClose,
  onSubmit,
}: Gate2AuthorizeDialogProps) {
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit() {
    if (note.length > NOTE_MAX_CHARS) {
      setError(`Catatan maksimum ${NOTE_MAX_CHARS} karakter.`);
      return;
    }
    setSubmitting(true);
    setError(null);
    const result = await onSubmit(note);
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
            {submitting ? "Mengesahkan..." : "Sahkan & Catat ke Riwayat"}
          </button>
        </>
      }
      onClose={onClose}
      subtitle={`Pengesahan oleh Peninjau · ${data.peninjauName}`}
      title={`Otorisasi Berkas Akhir ${data.nextVersion}`}
      titleId="gate2-authorize-title"
    >
      <Gate2SummaryBox rows={gate2DialogSummary(data)} />

      <div>
        <label
          className="block text-label-md text-on-surface"
          htmlFor="gate2-authorize-note"
        >
          Catatan Pengesahan Peninjau (opsional)
        </label>
        <textarea
          className="mt-1 min-h-24 w-full resize-y rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-2 text-body-md text-on-surface focus:border-primary focus:outline-none"
          id="gate2-authorize-note"
          onChange={(event) => setNote(event.target.value)}
          placeholder="Contoh: seluruh perbaikan telah sesuai panduan skema."
          rows={3}
          value={note}
        />
      </div>

      <p className="text-body-sm text-on-surface-variant">
        Setelah disahkan, berkas final {data.nextVersion} akan dibuat, dicatat ke
        Riwayat, dan dipantau status pustakanya selama 7 hari.
      </p>

      {error ? (
        <p
          className="rounded-md border border-error bg-error-container px-3 py-2 text-body-sm text-on-error-container"
          role="alert"
        >
          {error}
        </p>
      ) : null}
    </ApprovalModal>
  );
}
