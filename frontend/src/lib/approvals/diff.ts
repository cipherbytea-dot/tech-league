import type {
  Confidence,
  RevisionChange,
  RevisionDiff,
  RevisionDiffSummary,
} from "@/lib/api/types";

import { previewElementLabel } from "./revision";

export interface RevisionChangeView {
  id: string;
  title: string;
  location: string;
  before: string;
  after: string;
  confidence: Confidence;
  confidenceLabel: string;
}

const CONFIDENCE_LABELS: Record<Confidence, string> = {
  pasti: "Keyakinan pasti",
  perkiraan: "Keyakinan perkiraan",
  model: "Perkiraan model",
};

const CONFIDENCE_TONES: Record<
  Confidence,
  "success" | "warning" | "neutral"
> = {
  pasti: "success",
  perkiraan: "warning",
  model: "neutral",
};

export function formatCount(value: number): string {
  return new Intl.NumberFormat("id-ID").format(value);
}

export function confidenceLabel(confidence: Confidence): string {
  return CONFIDENCE_LABELS[confidence] ?? confidence;
}

export function confidenceTone(
  confidence: Confidence,
): "success" | "warning" | "neutral" {
  return CONFIDENCE_TONES[confidence] ?? "neutral";
}

export function locatorLabel(
  locator: Record<string, unknown> | null,
): string {
  if (!locator || typeof locator.section !== "number") {
    return "";
  }
  return `Bagian ${locator.section + 1}`;
}

export function revisionChangeView(
  change: RevisionChange,
  index: number,
): RevisionChangeView {
  return {
    after: change.after,
    before: change.before,
    confidence: change.confidence,
    confidenceLabel: confidenceLabel(change.confidence),
    id: `${change.finding_id}-${change.element}-${index}`,
    location: locatorLabel(change.locator),
    title: previewElementLabel(change.element),
  };
}

export function revisionDiffSummaryText(summary: RevisionDiffSummary): string {
  return `${formatCount(summary.changed)} perubahan · ${formatCount(summary.skipped)} dilewati · ${formatCount(summary.warnings)} peringatan`;
}

export function revisionRangeLabel(diff: RevisionDiff): string {
  const base = diff.base.version_label ?? "v?";
  const output = diff.output.version_label ?? "v?";
  return `${base} → ${output}`;
}
