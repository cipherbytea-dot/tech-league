export type Role = "pengusul" | "peninjau";

export type ProjectStatus =
  | "draft"
  | "checking"
  | "needs_revision"
  | "awaiting_review"
  | "submitted"
  | "archived";

export type DocumentKind = "guide" | "draft" | "endorsement";

export type RunStatus =
  | "queued"
  | "running"
  | "awaiting_gate1"
  | "awaiting_gate2"
  | "completed"
  | "rejected"
  | "failed"
  | "cancelled";

export type RunEventType =
  | "plan"
  | "tool_call"
  | "tool_result"
  | "finding"
  | "gate"
  | "status"
  | "error";

export type PlanStepStatus = "pending" | "running" | "done" | "skipped";

export interface PlanStep {
  step: number;
  action: string;
  label: string;
  status: PlanStepStatus;
}

export interface RunEvent {
  seq: number;
  type: RunEventType;
  tool_name: string | null;
  message: string | null;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface RunError {
  code: string;
  message: string;
  retryable?: boolean;
}

export interface Run {
  id: string;
  project_id: string;
  status: RunStatus;
  goal: string;
  plan: PlanStep[] | null;
  penggugur_open: number;
  catatan_open: number;
  readiness_score: number | null;
  error: RunError | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface ReviewerSummary {
  id: string;
  full_name: string;
}

export interface DocumentSummary {
  id: string;
  kind: DocumentKind;
  version_label: string | null;
  original_filename: string;
  size_bytes: number;
  page_count: number | null;
  note: string | null;
  created_at: string;
}

export interface Project {
  id: string;
  title: string;
  scheme_code: string;
  scheme_name: string;
  institution: string;
  status: ProjectStatus;
  deadline_at: string;
  deadline_label: string;
  days_remaining_wib: number;
  penggugur_open: number;
  catatan_open: number;
  readiness_score: number | null;
  latest_run_id: string | null;
  reviewer: ReviewerSummary | null;
  data_consent_at: string | null;
  retention_expires_at: string | null;
  created_at: string;
}

export interface ProjectDetail extends Project {
  documents: DocumentSummary[];
}

export type ProjectListItem = Pick<
  Project,
  | "id"
  | "title"
  | "scheme_code"
  | "scheme_name"
  | "institution"
  | "status"
  | "deadline_at"
  | "deadline_label"
  | "days_remaining_wib"
  | "penggugur_open"
  | "catatan_open"
  | "readiness_score"
  | "latest_run_id"
  | "created_at"
> & {
  /** Label versi dokumen yang diperiksa, mis. "v2 · Word". */
  document_badge?: ProjectDocumentBadge | null;
  /** Ringkasan topik temuan yang perlu diperbaiki. */
  finding_summary?: string | null;
  /** Ringkasan pemeriksaan daftar pustaka; kosong sampai Fase 3. */
  reference_summary?: ReferenceSummary | null;
  /** Jumlah artikel ditarik penerbit pada proyek ini. */
  retracted_count?: number;
};

export interface ProjectDocumentBadge {
  version_label: string;
  format: "docx" | "pdf";
  estimated?: boolean;
}

export interface ReferenceSummary {
  status: "verified" | "review" | "problem";
  label: string;
  detail: string;
  icon?: "alert" | "retracted";
}

export type ProjectList = Paginated<ProjectListItem>;

export interface Readiness {
  project_id: string;
  latest_run_id: string | null;
  penggugur_open: number;
  catatan_open: number;
  readiness_score: number | null;
  deadline_at: string;
  deadline_label: string;
  days_remaining_wib: number;
  deadline_state: "on_track" | "close" | "overdue";
  status: ProjectStatus;
}

export interface ToolMeta {
  name: string;
  label: string;
  category: string;
  deterministic: boolean;
  external: boolean;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface CancelRunResponse {
  run_id: string;
  status: RunStatus;
}
