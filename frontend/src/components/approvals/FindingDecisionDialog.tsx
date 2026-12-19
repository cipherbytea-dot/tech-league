"use client";

import { useState } from "react";

import type {
  ApprovalDecisionKind,
  ApprovalDecisionState,
  ApprovalFindingView,
  ApprovalActionResult,
} from "@/lib/approvals/model";
import {
  revisionActionFromForm,
  revisionFormFromAction,
  type RevisionFormState,
} from "@/lib/approvals/revision";

import { ApprovalModal } from "./ApprovalModal";
import { FindingDecisionForm } from "./FindingDecisionForm";

interface FindingDecisionDialogProps {
  finding: ApprovalFindingView;
  state: ApprovalDecisionState;
  onClose: () => void;
  onSave: (
    findingId: string,
    decision: ApprovalDecisionKind,
    note: string,
    editedAction: unknown,
  ) => ApprovalActionResult;
}

const DEFAULT_EDIT_ACTION = {
  action: "set_line_spacing" as const,
  params: { value: 1.5 },
};

export function FindingDecisionDialog({
  finding,
  state,
  onClose,
  onSave,
}: FindingDecisionDialogProps) {
  const initialAction = state.editedAction ?? finding.editableProposal;
  const [decision, setDecision] = useState<ApprovalDecisionKind>(state.decision);
  const [note, setNote] = useState(state.note);
  const [form, setForm] = useState<RevisionFormState>(() =>
    revisionFormFromAction(initialAction ?? DEFAULT_EDIT_ACTION),
  );
  const [error, setError] = useState<string | null>(null);
  const canEdit = initialAction !== null;

  function changeDecision(next: ApprovalDecisionKind) {
    setDecision(next);
    setError(null);
  }

  function handleSubmit() {
    let editedAction: unknown = null;
    if (decision === "edit") {
      if (!canEdit) {
        setError("Suntingan otomatis tidak tersedia untuk temuan ini.");
        return;
      }
      const parsed = revisionActionFromForm(form);
      if (!parsed.ok) {
        setError(parsed.error);
        return;
      }
      editedAction = parsed.action;
    }
    const result = onSave(finding.id, decision, note, editedAction);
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
            className="rounded-full bg-primary px-5 py-2 text-label-md text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
            onClick={handleSubmit}
            type="button"
          >
            Simpan Keputusan
          </button>
        </>
      }
      onClose={onClose}
      subtitle={finding.title}
      title="Ubah Keputusan Temuan"
      titleId="finding-decision-title"
    >
      <FindingDecisionForm
        canEdit={canEdit}
        decision={decision}
        error={error}
        form={form}
        note={note}
        onDecisionChange={changeDecision}
        onFormChange={setForm}
        onNoteChange={setNote}
      />
    </ApprovalModal>
  );
}
