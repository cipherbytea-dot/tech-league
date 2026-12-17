"use client";

import { DeleteProjectDialogPanel } from "./DeleteProjectDialogPanel";

interface DeleteProjectDialogProps {
  projectTitle: string;
  pending: boolean;
  onClose: () => void;
  onConfirm: () => Promise<void>;
}

export function DeleteProjectDialog({
  projectTitle,
  pending,
  onClose,
  onConfirm,
}: DeleteProjectDialogProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <button
        aria-label="Tutup dialog"
        className="absolute inset-0 bg-on-background/40"
        onClick={onClose}
        type="button"
      />
      <DeleteProjectDialogPanel
        onClose={onClose}
        onConfirm={onConfirm}
        pending={pending}
        projectTitle={projectTitle}
      />
    </div>
  );
}
