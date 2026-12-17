"use client";

import { useEffect, useState } from "react";

import { IconAlert, IconClose, IconTrash } from "@/components/icons";
import { canConfirmDelete } from "@/lib/history/delete";
import type { HistoryData } from "@/lib/history/model";

import { DeleteModalBody } from "./DeleteModalBody";

interface DeleteProjectModalProps {
  data: HistoryData;
  busy: boolean;
  onClose: () => void;
  onConfirm: (confirmed: boolean) => void;
}

const TITLE_ID = "delete-project-title";

export function DeleteProjectModal({
  data,
  busy,
  onClose,
  onConfirm,
}: DeleteProjectModalProps) {
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && !busy) {
        onClose();
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [busy, onClose]);

  const enabled = canConfirmDelete(checked) && !busy;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-gutter-md">
      <button
        aria-label="Tutup dialog"
        className="absolute inset-0 bg-on-background/40"
        onClick={() => {
          if (!busy) {
            onClose();
          }
        }}
        type="button"
      />
      <div
        aria-labelledby={TITLE_ID}
        aria-modal="true"
        className="relative max-h-[90vh] w-full max-w-[460px] overflow-y-auto rounded-lg border border-error bg-surface-container-lowest"
        role="alertdialog"
      >
        <div className="flex items-start justify-between gap-4 border-b border-outline-variant px-gutter-lg py-gutter-md">
          <div className="flex items-start gap-2">
            <IconAlert className="mt-1 size-5 shrink-0 text-error" />
            <h2 className="font-serif text-title-lg text-on-surface" id={TITLE_ID}>
              Hapus Data Proyek Sekarang?
            </h2>
          </div>
          <button
            aria-label="Tutup dialog"
            className="rounded-sm border border-outline-variant p-1 text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
            disabled={busy}
            onClick={onClose}
            type="button"
          >
            <IconClose className="size-4" />
          </button>
        </div>
        <div className="space-y-gutter-md px-gutter-lg py-gutter-md">
          <DeleteModalBody
            busy={busy}
            checked={checked}
            data={data}
            onCheckedChange={setChecked}
          />
        </div>
        <div className="flex flex-col-reverse gap-2 border-t border-outline-variant bg-surface-container-low px-gutter-lg py-gutter-md sm:flex-row sm:justify-end">
          <button
            className="rounded-md border border-outline-variant bg-surface-container-lowest px-4 py-2 text-label-md text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:opacity-60"
            disabled={busy}
            onClick={onClose}
            type="button"
          >
            Batal
          </button>
          <button
            className="inline-flex items-center justify-center gap-2 rounded-md bg-error px-4 py-2 text-label-md text-on-error transition-colors duration-100 ease-out hover:opacity-90 disabled:cursor-not-allowed disabled:bg-surface-container-low disabled:text-on-surface-variant"
            disabled={!enabled}
            onClick={() => onConfirm(checked)}
            type="button"
          >
            <IconTrash className="size-4" />
            {busy ? "Menghapus..." : "Hapus Permanen"}
          </button>
        </div>
      </div>
    </div>
  );
}
