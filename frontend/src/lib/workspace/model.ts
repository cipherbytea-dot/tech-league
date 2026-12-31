import type {
  Confidence,
  FindingStatus,
  PlanStepStatus,
  Reference,
  ReferenceCounts,
  Severity,
  VerificationSource,
} from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";

export type WorkspaceTab = "temuan" | "pustaka";

export type WorkspaceViewMode = "percakapan" | "hasil";

export type FindingSource = "findings" | "approvals";

export interface FindingView {
  id: string;
  code: string | null;
  title: string;
  description: string | null;
  severity: Severity;
  confidence: Confidence | null;
  status: FindingStatus | null;
  guidePage: number | null;
  draftPage: number | null;
  excerpt: string | null;
  proposalAction: string | null;
  ruleQuote: string | null;
  ruleNote: string | null;
  draftQuote: string | null;
  draftNote: string | null;
  detailNote: string | null;
  listSubtitle: string | null;
  suggestedAction: string | null;
  source: FindingSource;
  revisionNotePrefill: string | null;
}

export interface FindingGroups {
  penggugur: FindingView[];
  catatan: FindingView[];
}

export interface WorkspaceAgentStep {
  step: number;
  label: string;
  note: string;
  status: PlanStepStatus;
}

export interface TriageSummary {
  penggugur: number;
  catatan: number;
}

export type SourceTraceState =
  | "retracted"
  | "matched"
  | "not_found"
  | "mismatch"
  | "skipped"
  | "unavailable";

export interface SourceTraceChip {
  source: VerificationSource;
  order: number;
  label: string;
  state: SourceTraceState;
  detail: string | null;
  tone: StatusTone;
}

export type ComparisonTone = "neutral" | "success" | "warning" | "error";

export interface ComparisonRow {
  label: string;
  draft: string;
  source: string;
  tone: ComparisonTone;
}

export interface ReplacementSuggestion {
  title: string;
  doi: string | null;
  verifiedVia: VerificationSource;
}

export interface ReferenceView {
  reference: Reference;
  number: number;
  draftPage: number | null;
  listSubtitle: string | null;
  description: string;
  comparisonHeading: string;
  comparisonRows: ComparisonRow[];
  replacement: ReplacementSuggestion | null;
}

export interface ReferenceDataset {
  views: ReferenceView[];
  counts: ReferenceCounts;
}

export interface SourceStatusCard {
  source: VerificationSource;
  label: string;
  detail: string;
  tone: ComparisonTone;
}

export interface SourceOutage {
  failedAt: string | null;
  cards: SourceStatusCard[];
}

export interface MeasurementCard {
  key: string;
  label: string;
  value: string;
  detail: string | null;
  tone: ComparisonTone;
  detailStyle?: "dot" | "paren";
}

export interface MeasurementSummary {
  title: string;
  pagesLabel: string | null;
  available: boolean;
  cards: MeasurementCard[];
  note: string | null;
}

export interface PanelStatus {
  loading: boolean;
  error: string | null;
  notice?: string | null;
}

export interface TextBadge {
  label: string;
  tone: StatusTone;
}

export type WorkspaceScenario = "normal" | "offline";
