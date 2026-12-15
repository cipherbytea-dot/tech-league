import type { FindingView } from "@/lib/workspace/model";

interface FindingEvidenceBoxesProps {
  finding: FindingView;
}

function guideLabel(page: number | null): string {
  return page === null ? "Aturan Panduan" : `Aturan Panduan · Hal. ${page}`;
}

function draftLabel(page: number | null): string {
  return page === null
    ? "Isi Draf Anda · Seluruh draf"
    : `Isi Draf Anda · Hal. ${page}`;
}

export function hasFindingEvidence(finding: FindingView): boolean {
  return (
    finding.ruleQuote !== null ||
    finding.draftQuote !== null ||
    finding.excerpt !== null ||
    finding.guidePage !== null ||
    finding.draftPage !== null
  );
}

export function FindingEvidenceBoxes({ finding }: FindingEvidenceBoxesProps) {
  const draftTone =
    finding.severity === "penggugur"
      ? "border-error bg-error-container text-on-error-container"
      : "border-warning bg-warning-container text-on-warning-container";

  return (
    <>
      <div className="my-gutter-lg border-t border-outline-variant" />
      <div className="grid gap-gutter-sm md:grid-cols-2">
        <div className="rounded-md border border-outline-variant bg-surface-container-low p-gutter-md">
          <p className="font-mono text-mono-sm text-on-surface-variant">
            {guideLabel(finding.guidePage)}
          </p>
          <p className="mt-2 font-mono text-title-md text-on-surface">
            {finding.ruleQuote ??
              finding.description ??
              "Rincian panduan belum tersedia."}
          </p>
          {finding.ruleNote ? (
            <p className="mt-2 text-body-sm text-on-surface-variant">
              {finding.ruleNote}
            </p>
          ) : null}
        </div>
        <div className={`rounded-md border p-gutter-md ${draftTone}`}>
          <p className="font-mono text-mono-sm">
            {draftLabel(finding.draftPage)}
          </p>
          <p className="mt-2 font-mono text-title-md">
            {finding.draftQuote ??
              finding.excerpt ??
              "Cuplikan draf belum tersedia."}
          </p>
          {finding.draftNote ? (
            <p className="mt-2 text-body-sm">{finding.draftNote}</p>
          ) : null}
        </div>
      </div>
    </>
  );
}
