"use client";

import { useEffect, useState } from "react";

import { IconClose } from "@/components/icons";
import type { FindingView } from "@/lib/workspace/model";
import {
  revisionDialogSubtitle,
  revisionNotePrefill,
  type MarkedRevisionInput,
} from "@/lib/workspace/revision";

import { MarkRevisionForm } from "./MarkRevisionForm";

interface MarkRevisionDialogProps {
  finding: FindingView;
  onClose: () => void;
  onSave: (input: MarkedRevisionInput) => void;
}

export function MarkRevisionDialog({
  finding,
  onClose,
  onSave,
}: MarkRevisionDialogProps) {
  const [note, setNote] = useState(() => revisionNotePrefill(finding));
  const [includeChecklist, setIncludeChecklist] = useState(true);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  function handleSave() {
    onSave({
      findingId: finding.id,
      includeChecklist,
      note,
      title: finding.title,
    });
    onClose();
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-gutter-md">
      <button
        aria-label="Tutup dialog"
        className="animate-backdrop-fade absolute inset-0 bg-on-background/40"
        onClick={onClose}
        type="button"
      />
      <div
        aria-labelledby="mark-revision-title"
        aria-modal="true"
        className="animate-dialog-in relative w-full max-w-lg overflow-hidden rounded-lg border border-outline-variant bg-surface-container-lowest"
        role="dialog"
      >
        <div className="flex items-start justify-between gap-gutter-md border-b border-outline-variant px-gutter-lg py-gutter-md">
          <div className="min-w-0">
            <h2
              className="font-serif text-title-lg text-on-surface"
              id="mark-revision-title"
            >
              Tandai untuk Revisi
            </h2>
            <p className="mt-1 text-body-sm text-on-surface-variant">
              {revisionDialogSubtitle(finding)}
            </p>
          </div>
          <button
            aria-label="Tutup dialog"
            className="rounded-sm border border-outline-variant p-1 text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
            onClick={onClose}
            type="button"
          >
            <IconClose className="size-4" />
          </button>
        </div>
        <MarkRevisionForm
          includeChecklist={includeChecklist}
          note={note}
          onCancel={onClose}
          onIncludeChecklistChange={setIncludeChecklist}
          onNoteChange={setNote}
          onSave={handleSave}
        />
      </div>
    </div>
  );
}
