import type { ApprovalDecisionKind } from "@/lib/approvals/model";
import {
  formatRevisionActionAfter,
  revisionActionFromForm,
  type RevisionFormState,
} from "@/lib/approvals/revision";
import { NOTE_MAX_CHARS } from "@/lib/approvals/validation";

import { RevisionActionFields } from "./RevisionActionFields";

interface FindingDecisionFormProps {
  decision: ApprovalDecisionKind;
  note: string;
  form: RevisionFormState;
  canEdit: boolean;
  error: string | null;
  onDecisionChange: (decision: ApprovalDecisionKind) => void;
  onNoteChange: (note: string) => void;
  onFormChange: (form: RevisionFormState) => void;
}

const DECISION_OPTIONS: { value: ApprovalDecisionKind; label: string }[] = [
  { value: "accept", label: "Setujui" },
  { value: "edit", label: "Edit" },
  { value: "reject", label: "Tolak" },
];

export function FindingDecisionForm({
  decision,
  note,
  form,
  canEdit,
  error,
  onDecisionChange,
  onNoteChange,
  onFormChange,
}: FindingDecisionFormProps) {
  const parsedAction = revisionActionFromForm(form);

  return (
    <>
      <div>
        <p className="text-label-md text-on-surface">Keputusan Pengusul</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {DECISION_OPTIONS.map((option) => {
            const disabled = option.value === "edit" && !canEdit;
            return (
              <button
                aria-pressed={decision === option.value}
                className={`rounded-full border px-4 py-1.5 text-label-md transition-colors duration-100 ease-out disabled:cursor-not-allowed disabled:opacity-50 ${
                  decision === option.value
                    ? "border-primary bg-primary text-on-primary"
                    : "border-outline-variant text-on-surface-variant hover:bg-surface-container-low"
                }`}
                disabled={disabled}
                key={option.value}
                onClick={() => onDecisionChange(option.value)}
                type="button"
              >
                {option.label}
              </button>
            );
          })}
        </div>
        {!canEdit ? (
          <p className="mt-2 text-body-sm text-on-surface-variant">
            Suntingan otomatis tidak tersedia untuk temuan ini; pilih setujui
            atau tolak.
          </p>
        ) : null}
      </div>

      {decision === "edit" ? (
        <div className="space-y-2">
          <RevisionActionFields form={form} onChange={onFormChange} />
          <p className="font-mono text-mono-sm text-primary">
            Pratinjau setelah disunting:{" "}
            {parsedAction.ok
              ? formatRevisionActionAfter(parsedAction.action)
              : "belum valid"}
          </p>
        </div>
      ) : null}

      <div>
        <label
          className="block text-label-md text-on-surface"
          htmlFor="finding-note"
        >
          Catatan untuk peninjau (opsional)
        </label>
        <textarea
          className="mt-1 min-h-24 w-full resize-y rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-2 text-body-md text-on-surface focus:border-primary focus:outline-none"
          id="finding-note"
          onChange={(event) => onNoteChange(event.target.value)}
          placeholder="Jelaskan alasan atau konteks keputusan Anda."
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
    </>
  );
}
