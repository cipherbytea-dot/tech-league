import { StatusBadge } from "@/components/tracking/StatusBadge";
import {
  decisionBadge,
  editSummaryText,
  severityLabel,
  severityTone,
  type ApprovalDecisionState,
  type ApprovalFindingView,
} from "@/lib/approvals/model";

import { FindingEvidence } from "./FindingEvidence";

interface FindingComparisonCardProps {
  finding: ApprovalFindingView;
  state: ApprovalDecisionState;
  editable: boolean;
  onToggle: (findingId: string) => void;
  onOpenDialog: (findingId: string) => void;
}

export function FindingComparisonCard({
  finding,
  state,
  editable,
  onToggle,
  onOpenDialog,
}: FindingComparisonCardProps) {
  const badge = decisionBadge(state);

  return (
    <article className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex min-w-0 items-start gap-2">
          <input
            aria-label={`Setujui temuan: ${finding.title}`}
            checked={state.decision !== "reject"}
            className="mt-0.5 size-6 shrink-0 accent-primary disabled:opacity-70"
            disabled={!editable}
            onChange={() => onToggle(finding.id)}
            type="checkbox"
          />
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-serif text-title-md text-on-surface sm:text-title-lg">
                {finding.title}
              </h3>
              <StatusBadge tone={severityTone(finding.severity)}>
                {severityLabel(finding.severity)}
              </StatusBadge>
              <StatusBadge tone={badge.tone}>{badge.label}</StatusBadge>
            </div>
            <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
              {finding.metadata}
            </p>
          </div>
        </div>
        {editable ? (
          <button
            className="inline-flex min-h-6 shrink-0 items-center rounded-sm px-2 py-1 text-label-sm text-primary transition-colors duration-100 ease-out hover:bg-surface-container-low"
            onClick={() => onOpenDialog(finding.id)}
            type="button"
          >
            Ubah Catatan
          </button>
        ) : null}
      </div>

      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <div className="rounded-md border border-error bg-error-container/50 px-3 py-2">
          <p className="text-label-sm text-error">{finding.oldLabel}</p>
          <p className="mt-1 break-words text-body-sm text-on-surface">
            {finding.oldText}
          </p>
        </div>
        <div className="rounded-md border border-success bg-success-container/50 px-3 py-2">
          <p className="text-label-sm text-success">{finding.newLabel}</p>
          <p className="mt-1 break-words text-body-sm text-on-surface">
            {finding.newText}
          </p>
        </div>
      </div>

      <FindingEvidence finding={finding} />

      {state.decision === "edit" && state.editedAction ? (
        <p className="mt-3 font-mono text-mono-sm text-primary">
          Suntingan Anda: {editSummaryText(state.editedAction)}
        </p>
      ) : null}

      {state.note.trim() ? (
        <p className="mt-3 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2 text-body-sm text-on-surface-variant">
          Catatan Anda: {state.note}
        </p>
      ) : null}
    </article>
  );
}
