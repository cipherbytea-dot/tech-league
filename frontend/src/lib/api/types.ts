export type Role = "peneliti";

export type ProjectStatus =
  | "draft"
  | "checking"
  | "needs_revision"
  | "submitted"
  | "archived";

export type DocumentKind = "guide" | "draft" | "endorsement";

export type RunStatus =
  | "queued"
  | "running"
  | "awaiting_approval"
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
  | "error"
  | "thought";

export type PlanStepStatus = "pending" | "running" | "done" | "skipped";

export interface PlanStep {
  step: number;
  action: string;
  label: string;
  status: PlanStepStatus;
  reason?: string;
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
  proposal_type?: ProposalType;
  status: ProjectStatus;
  /** Usang: dipertahankan untuk kompatibilitas API; UI tidak menampilkan tenggat. */
  deadline_at: string | null;
  /** Usang: dipertahankan untuk kompatibilitas API; UI tidak menampilkan tenggat. */
  deadline_label: string | null;
  /** Usang: dipertahankan untuk kompatibilitas API; UI tidak menampilkan tenggat. */
  days_remaining_wib: number | null;
  penggugur_open: number;
  catatan_open: number;
  readiness_score: number | null;
  latest_run_id: string | null;
  data_consent_at: string | null;
  retention_expires_at: string | null;
  created_at: string;
  updated_at: string;
  awaiting_approval: boolean;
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
  | "proposal_type"
  | "status"
  | "deadline_at"
  | "deadline_label"
  | "days_remaining_wib"
  | "penggugur_open"
  | "catatan_open"
  | "readiness_score"
  | "latest_run_id"
  | "created_at"
  | "updated_at"
  | "awaiting_approval"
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
  /** Usang: null bila proyek tanpa tenggat. */
  deadline_at: string | null;
  deadline_label: string | null;
  days_remaining_wib: number | null;
  deadline_state: "on_track" | "close" | "overdue" | null;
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

export type CitationStyle = "apa" | "ieee" | "auto";
export type ProposalType = "penelitian" | "pengabdian" | "pendidikan";

export interface RulesetSummary {
  id: string;
  scheme_code: string;
  name: string;
  institution: string;
  proposal_type?: ProposalType;
  year: number;
  version: number;
  rule_count: number;
  /** Tenggat skema; null bila pustaka aturan belum melengkapinya. */
  deadline_at: string | null;
  deadline_label: string | null;
}

export interface CreateProjectInput {
  title: string;
  scheme_code?: string;
  scheme_name?: string;
  institution: string;
  proposal_type?: ProposalType;
  deadline_at?: string | null;
  /** Aditif 1.0.11; default backend AUTO. */
  citation_style?: CitationStyle;
}

export interface ProjectWarning {
  code: string;
  message: string;
}

export interface CreatedProject extends Project {
  warnings: ProjectWarning[];
}

export interface ConsentResponse {
  data_consent_at: string;
  retention_expires_at: string;
}

export interface UploadedDocument {
  id: string;
  project_id: string;
  kind: DocumentKind;
  version_label: string | null;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  sha256: string;
  storage_key: string;
  created_at: string;
}

export interface UploadDocumentInput {
  file: File;
  kind: DocumentKind;
  versionLabel?: string | null;
  note?: string | null;
  idempotencyKey: string;
}

export interface StartRunInput {
  goal: string;
  ruleset_id: string | null;
  guide_document_id: string | null;
  draft_document_id: string | null;
}

export interface StartRunResponse {
  run_id: string;
  status: RunStatus;
  created_at: string;
}

export type Severity = "penggugur" | "catatan";

export type Confidence = "pasti" | "perkiraan" | "model";

export type FindingStatus =
  | "open"
  | "accepted"
  | "edited"
  | "rejected"
  | "fixed";

export interface DraftLocator {
  section: number;
  paragraph: number;
  char: number;
}

export interface FindingEvidence {
  guide_page: number | null;
  draft_page: number | null;
  draft_locator: DraftLocator | null;
  excerpt?: string | null;
}

export interface FindingProposal {
  action: string;
  params: Record<string, unknown>;
}

export interface Finding {
  id: string;
  code: string;
  title: string;
  description: string;
  severity: Severity;
  confidence: Confidence;
  evidence: FindingEvidence;
  status: FindingStatus;
  proposal: FindingProposal | null;
}

export type ReferenceStatus = "verified" | "review" | "problem";

export type VerificationSource = "crossref" | "openalex" | "doaj";

export interface MetadataMatch {
  title: number;
  authors: number;
  journal: number;
  year_match: boolean;
}

export interface Reference {
  id: string;
  raw_text: string;
  doi: string | null;
  title: string | null;
  authors: string | null;
  year: number | null;
  journal: string | null;
  status: ReferenceStatus;
  verified_via: VerificationSource | null;
  metadata_match: MetadataMatch | null;
  retraction_note: string | null;
  checked_at: string | null;
}

export interface ReferenceCounts {
  verified: number;
  review: number;
  problem: number;
  total: number;
}

export interface VerificationAttempt {
  source: VerificationSource;
  query: string | null;
  found: boolean;
  http_status: number | null;
  latency_ms: number | null;
  error_code: string | null;
  created_at: string;
}

export interface ReverifyReferenceResponse {
  reference_id: string;
  job_status: string;
}

export interface ApprovalFinding {
  finding_id: string;
  title: string;
  severity: Severity;
  suggested_action: string;
}

export interface RevisionPreview {
  finding_id: string;
  element: string;
  before: string | null;
  after: string | null;
}

export interface SubmissionPackage {
  filename: string;
  size_bytes: number;
  sha256: string;
}

export interface RunApprovals {
  run_id: string;
  status: RunStatus;
  pending_approval: boolean;
  findings: ApprovalFinding[];
  revisions_preview: RevisionPreview[];
}

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  institution: string | null;
}

export interface AuthPayload {
  user: AuthUser;
  access_token: string;
  token_type: "bearer";
  expires_in: number;
}

export type MarginSide = "top" | "right" | "bottom" | "left";

export type RevisionActionPayload =
  | { action: "set_margin"; params: { side: MarginSide; cm: number } }
  | { action: "set_font_family"; params: { family: string } }
  | { action: "set_font_size"; params: { pt: number } }
  | { action: "set_line_spacing"; params: { value: number } }
  | {
      action: "normalize_citation_style";
      params: { style: "apa" | "ieee" };
    };

export type ApprovalDecisionValue = "accept" | "edit" | "reject";

export type RevisionStatus = "draft" | "approved" | "rejected";

export interface RevisionSummary {
  id: string;
  run_id: string;
  status: RevisionStatus;
  base_document_id: string;
  output_document_id: string;
  created_at: string;
}

export interface RevisionDocumentRef {
  document_id: string;
  version_label: string | null;
  filename: string;
}

export interface RevisionChange {
  finding_id: string;
  element: string;
  locator: Record<string, unknown> | null;
  before: string;
  after: string;
  confidence: Confidence;
}

export interface RevisionDiffSummary {
  changed: number;
  skipped: number;
  warnings: number;
}

export interface RevisionDiff {
  revision_id: string;
  base: RevisionDocumentRef;
  output: RevisionDocumentRef;
  changes: RevisionChange[];
  summary: RevisionDiffSummary;
}

export interface RevisionFile {
  blob: Blob;
  filename: string;
}

export interface FinalApprovalDecisionRequest {
  finding_id: string;
  decision: ApprovalDecisionValue;
  edited_payload?: RevisionActionPayload;
  note: string | null;
}

export interface FinalApprovalResponse {
  run_id: string;
  status: RunStatus;
  replayed?: boolean;
}

export interface ProjectRunItem {
  id: string;
  status: RunStatus;
  created_at: string;
  penggugur_open: number;
  catatan_open: number;
  finding_count: number;
  readiness_score: number | null;
  revision_id: string | null;
  version_label: string | null;
  document_format: "docx" | "pdf" | null;
  filename: string | null;
  base_document_id: string | null;
  output_document_id: string | null;
  is_final: boolean;
  finding_codes: string[];
  fixed_codes: string[];
}

export interface AuditActor {
  id: string | null;
  full_name: string;
  role: Role | null;
}

export interface AuditLogItem {
  id: string;
  action: string;
  actor: AuditActor;
  target_type: string | null;
  target_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export type ArtifactKind = "revision_docx" | "report_pdf" | "package_zip";

export interface ArtifactItem {
  id: string;
  run_id: string | null;
  kind: ArtifactKind;
  sha256: string;
  size_bytes: number;
  created_at: string;
}

export interface MonitoringJobItem {
  reference_id: string;
  next_run_at: string;
  last_run_at: string | null;
  last_status: ReferenceStatus | null;
  is_active: boolean;
}

export type MonitoringAlertKind = "retraction" | "source_unavailable";

export interface MonitoringAlertItem {
  id: string;
  reference_id: string;
  kind: MonitoringAlertKind;
  message: string;
  acknowledged_at: string | null;
  created_at: string;
}

export interface ProjectMonitoring {
  jobs: MonitoringJobItem[];
  alerts: MonitoringAlertItem[];
}

export interface ShareLink {
  id: string;
  expires_at: string;
  revoked_at: string | null;
  created_at: string;
}

export interface ShareLinkCreateRequest {
  expires_in_days?: number;
}

export interface ShareLinkCreateResponse {
  id: string;
  token: string;
  url: string;
  expires_at: string;
}

export interface ShareLinkListResponse {
  items: ShareLink[];
  total: number;
  limit: number;
  offset: number;
}

export interface SharedProjectPayload {
  project: {
    title: string;
    scheme_name: string;
    deadline_label: string | null;
  };
  readiness: {
    penggugur_open: number;
    catatan_open: number;
    readiness_score: number | null;
  };
  findings: Array<{
    code: string;
    title: string;
    severity: Severity;
    confidence: Confidence;
    evidence: { guide_page: number | null; draft_page: number | null };
    status: FindingStatus;
  }>;
  references: Array<{
    title: string;
    authors: string;
    year: number;
    status: ReferenceStatus;
    verified_via: VerificationSource | null;
  }>;
  disclaimer: string;
}
