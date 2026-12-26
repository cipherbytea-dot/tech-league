import { StatusBadge } from "@/components/tracking/StatusBadge";
import { confidenceLabel, confidenceTone } from "@/lib/approvals/diff";
import { evidencePagesLabel } from "@/lib/approvals/evidence";
import type { ApprovalFindingView } from "@/lib/approvals/model";

interface FindingEvidenceProps {
  finding: Pick<ApprovalFindingView, "confidence" | "evidence">;
}

export function FindingEvidence({ finding }: FindingEvidenceProps) {
  const { confidence, evidence } = finding;
  if (!confidence && !evidence) {
    return (
      <p className="mt-3 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2 text-body-sm text-on-surface-variant">
        Rincian bukti dan keyakinan belum tersedia dari server.
      </p>
    );
  }

  return (
    <div className="mt-3 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-label-sm text-on-surface-variant">Bukti temuan</p>
        {confidence ? (
          <StatusBadge tone={confidenceTone(confidence)}>
            {confidenceLabel(confidence)}
          </StatusBadge>
        ) : (
          <StatusBadge tone="neutral">Keyakinan belum tersedia</StatusBadge>
        )}
      </div>
      {evidence ? (
        <>
          <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
            {evidencePagesLabel(evidence)}
          </p>
          {evidence.excerpt ? (
            <blockquote className="mt-2 border-l-2 border-primary pl-3 text-body-sm text-on-surface">
              {evidence.excerpt}
            </blockquote>
          ) : (
            <p className="mt-2 text-body-sm text-on-surface-variant">
              Kutipan draf belum tersedia dari server.
            </p>
          )}
        </>
      ) : (
        <p className="mt-2 text-body-sm text-on-surface-variant">
          Halaman bukti belum tersedia dari server.
        </p>
      )}
    </div>
  );
}
