"use client";

import { useState } from "react";

import type { ApprovalGateData, GateActionResult } from "@/lib/approvals/model";
import { NOTE_MAX_CHARS } from "@/lib/approvals/validation";

import { ApprovalModal } from "./ApprovalModal";

interface Gate2RejectDialogProps {
  data: ApprovalGateData;
  onClose: () => void;
  onSubmit: (note: string) => Promise<GateActionResult>;
}

export function Gate2RejectDialog({
  data,
  onClose,
  onSubmit,
}: Gate2RejectDialogProps) {
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit() {
    if (note.length > NOTE_MAX_CHARS) {
      setError(`Catatan maksimum ${NOTE_MAX_CHARS} karakter.`);
      return;
    }
    if (!note.trim()) {
      setError("Tuliskan alasan penolakan pengiriman.");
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
            className="rounded-full bg-error px-5 py-2 text-label-md text-on-error transition-colors duration-100 ease-out hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={submitting}
            onClick={() => {
              void handleSubmit();
            }}
            type="button"
          >
            {submitting ? "Mengirim..." : "Tolak Pengiriman"}
          </button>
        </>
      }
      onClose={onClose}
      subtitle={`Penolakan oleh Peninjau · ${data.peninjauName}`}
      title={`Tolak Pengiriman Berkas Akhir ${data.nextVersion}`}
      titleId="gate2-reject-title"
    >
      <p className="text-body-sm text-on-surface-variant">
        Berkas final {data.nextVersion} tidak akan dibuat atau dikirim. Alasan
        penolakan dicatat pada jejak audit.
      </p>
      <div>
        <label
          className="block text-label-md text-on-surface"
          htmlFor="gate2-reject-note"
        >
          Alasan penolakan
        </label>
        <textarea
          className="mt-1 min-h-24 w-full resize-y rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-2 text-body-md text-on-surface focus:border-primary focus:outline-none"
          id="gate2-reject-note"
          onChange={(event) => setNote(event.target.value)}
          placeholder="Jelaskan bagian yang masih perlu diperbaiki sebelum dikirim."
          rows={3}
          value={note}
        />
        <p className="mt-1 text-right font-mono text-mono-sm text-on-surface-variant">
          {note.length}/{NOTE_MAX_CHARS}
        </p>
      </div>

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
