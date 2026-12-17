"use client";

import { useRef, useState } from "react";

import { IconAlert, IconClose } from "@/components/icons";
import { useDialogFocus } from "@/lib/history/useDialogFocus";

import { DeleteProjectActions } from "./DeleteProjectActions";
import { DeleteProjectDetails } from "./DeleteProjectDetails";

interface DeleteProjectDialogPanelProps {
  projectTitle: string;
  pending: boolean;
  onClose: () => void;
  onConfirm: () => Promise<void>;
}

export function DeleteProjectDialogPanel({
  projectTitle,
  pending,
  onClose,
  onConfirm,
}: DeleteProjectDialogPanelProps) {
  const [confirmed, setConfirmed] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const checkboxRef = useRef<HTMLInputElement>(null);
  useDialogFocus(dialogRef, checkboxRef, onClose);

  return (
    <div
      aria-labelledby="delete-project-title"
      aria-modal="true"
      className="relative w-full max-w-md rounded-lg border border-outline-variant bg-surface-container-lowest"
      ref={dialogRef}
      role="dialog"
    >
      <div className="flex items-start justify-between gap-3 border-b border-outline-variant px-5 py-4">
        <h2
          className="flex items-start gap-2 font-serif text-title-lg text-on-surface"
          id="delete-project-title"
        >
          <IconAlert className="mt-0.5 size-5 shrink-0 text-error" />
          Hapus Data Proyek Sekarang?
        </h2>
        <button
          aria-label="Tutup dialog"
          className="rounded-sm border border-outline-variant p-1 text-on-surface-variant hover:bg-surface-container-low"
          onClick={onClose}
          type="button"
        >
          <IconClose className="size-4" />
        </button>
      </div>
      <DeleteProjectDetails
        checkboxRef={checkboxRef}
        confirmed={confirmed}
        disabled={pending}
        onConfirmedChange={setConfirmed}
        projectTitle={projectTitle}
      />
      <DeleteProjectActions
        confirmed={confirmed}
        onClose={onClose}
        onConfirm={() => {
          void onConfirm();
        }}
        pending={pending}
      />
    </div>
  );
}
