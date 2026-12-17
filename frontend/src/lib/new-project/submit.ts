import { ApiError } from "@/lib/api/client";
import type {
  CitationStyle,
  ConsentResponse,
  CreateProjectInput,
  CreatedProject,
  ProjectWarning,
  ProposalType,
  RulesetSummary,
  StartRunInput,
  StartRunResponse,
  UploadDocumentInput,
  UploadedDocument,
} from "@/lib/api/types";
import { DRAFT_VERSION_LABEL } from "@/lib/new-project/constants";

export type SubmitStep = "project" | "consent" | "guide" | "draft" | "run";

export interface NewProjectForm {
  title: string;
  schemeCode: string;
  proposalType: ProposalType;
  citationStyle: CitationStyle;
  guideFile: File | null;
  draftFile: File | null;
  goal: string;
  consent: boolean;
}

export interface NewProjectClient {
  createProject(input: CreateProjectInput): Promise<CreatedProject>;
  postConsent(projectId: string): Promise<ConsentResponse>;
  uploadDocument(
    projectId: string,
    input: UploadDocumentInput,
  ): Promise<UploadedDocument>;
  startRun(projectId: string, input: StartRunInput): Promise<StartRunResponse>;
}

export interface SubmitDependencies {
  client: NewProjectClient;
  makeIdempotencyKey: () => string;
  onProjectCreated?: (projectId: string) => void;
}

export interface SubmitResult {
  projectId: string;
  runId: string;
  warnings: ProjectWarning[];
}

const STEP_LABELS: Record<SubmitStep, string> = {
  project: "membuat proyek",
  consent: "menyimpan persetujuan data",
  guide: "mengunggah panduan proposal",
  draft: "mengunggah draf proposal",
  run: "memulai pemeriksaan",
};

const CODE_MESSAGES: Record<string, string> = {
  CONSENT_REQUIRED:
    "Persetujuan pemrosesan data belum tercatat. Centang persetujuan lalu coba lagi.",
  DATA_POLICY_RESTRICTED:
    "Unggahan ditutup pada lingkungan demo ini karena penyedia model hanya boleh memakai data sintetis. Data demo dimuat lewat perintah seed.",
  FILE_TOO_LARGE: "Berkas melebihi batas 10 MB. Pilih berkas yang lebih kecil.",
  UNSUPPORTED_MEDIA_TYPE:
    "Format berkas tidak didukung. Gunakan Word (.docx) atau PDF.",
  FILE_UNREADABLE:
    "Berkas tidak dapat dibaca. Periksa apakah berkas Word atau PDF-nya utuh.",
  DUPLICATE_DOCUMENT: "Berkas yang sama sudah pernah diunggah pada proyek ini.",
  RULESET_MISSING:
    "Pustaka aturan belum tersedia untuk skema ini. Unggah panduan proposal agar Telisik menyusunnya.",
  API_NOT_CONFIGURED:
    "Alamat backend belum diisi. Setel NEXT_PUBLIC_API_URL untuk memakai data sungguhan.",
  VALIDATION_ERROR: "Periksa kembali isian formulir.",
};

/** Mengubah galat API menjadi kalimat indikasi yang bisa ditampilkan. */
export function describeApiError(error: unknown, step: SubmitStep): string {
  if (error instanceof ApiError) {
    const mapped = CODE_MESSAGES[error.code];
    if (mapped && error.code !== "VALIDATION_ERROR") {
      return mapped;
    }
    if (error.status === 404 || error.status === 405) {
      return `Backend belum menyediakan layanan ${STEP_LABELS[step]}.`;
    }
    if (error.code === "VALIDATION_ERROR" && error.message) {
      return error.message;
    }
    if (mapped) {
      return mapped;
    }
    return error.message;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return `Gagal ${STEP_LABELS[step]}. Coba lagi.`;
}

export class SubmitStepError extends Error {
  readonly step: SubmitStep;
  readonly apiCause: unknown;

  constructor(step: SubmitStep, cause: unknown) {
    super(describeApiError(cause, step));
    this.name = "SubmitStepError";
    this.step = step;
    this.apiCause = cause;
  }
}

async function runStep<T>(
  step: SubmitStep,
  action: () => Promise<T>,
): Promise<T> {
  try {
    return await action();
  } catch (error) {
    throw new SubmitStepError(step, error);
  }
}

function buildProjectInput(
  values: NewProjectForm,
  ruleset: RulesetSummary,
): CreateProjectInput {
  if (!ruleset.deadline_at) {
    throw new SubmitStepError(
      "project",
      new Error(
        "Tenggat skema belum tersedia. Hubungi pengelola aturan sebelum memulai pemeriksaan.",
      ),
    );
  }
  return {
    citation_style: values.citationStyle,
    deadline_at: ruleset.deadline_at,
    institution: ruleset.institution,
    proposal_type: values.proposalType,
    scheme_code: ruleset.scheme_code,
    scheme_name: ruleset.name,
    title: values.title.trim(),
  };
}

async function uploadOrReuse(
  step: "guide" | "draft",
  deps: SubmitDependencies,
  projectId: string,
  file: File,
  kind: "guide" | "draft",
  versionLabel: string | null,
): Promise<UploadedDocument | null> {
  try {
    return await deps.client.uploadDocument(projectId, {
      file,
      idempotencyKey: deps.makeIdempotencyKey(),
      kind,
      versionLabel,
    });
  } catch (error) {
    // Berkas dengan sha256 sama sudah ada: lanjutkan alur, jangan unggah ganda.
    if (error instanceof ApiError && error.code === "DUPLICATE_DOCUMENT") {
      return null;
    }
    throw new SubmitStepError(step, error);
  }
}

/**
 * Membuat proyek baru bila belum ada. Bila `existingProjectId` diberikan,
 * proyek yang sudah dibuat dipakai ulang agar percobaan ulang tidak menghasilkan
 * proyek ganda.
 */
async function ensureProject(
  values: NewProjectForm,
  ruleset: RulesetSummary,
  deps: SubmitDependencies,
  existingProjectId: string | null,
): Promise<{ projectId: string; warnings: ProjectWarning[] }> {
  if (existingProjectId) {
    return { projectId: existingProjectId, warnings: [] };
  }

  const created = await runStep("project", () =>
    deps.client.createProject(buildProjectInput(values, ruleset)),
  );
  deps.onProjectCreated?.(created.id);
  return { projectId: created.id, warnings: created.warnings };
}

async function uploadDocuments(
  deps: SubmitDependencies,
  projectId: string,
  draftFile: File,
  guideFile: File | null,
): Promise<{ draft: UploadedDocument | null; guide: UploadedDocument | null }> {
  const guide = guideFile
    ? await uploadOrReuse("guide", deps, projectId, guideFile, "guide", null)
    : null;
  const draft = await uploadOrReuse(
    "draft",
    deps,
    projectId,
    draftFile,
    "draft",
    DRAFT_VERSION_LABEL,
  );
  return { draft, guide };
}

/**
 * Menjalankan rangkaian buat proyek → persetujuan → unggah → mulai periksa.
 */
export async function submitNewProject(
  values: NewProjectForm,
  ruleset: RulesetSummary,
  deps: SubmitDependencies,
  existingProjectId: string | null = null,
): Promise<SubmitResult> {
  if (!values.draftFile) {
    throw new SubmitStepError(
      "draft",
      new Error("Draf proposal wajib diunggah."),
    );
  }

  const { projectId, warnings } = await ensureProject(
    values,
    ruleset,
    deps,
    existingProjectId,
  );
  await runStep("consent", () => deps.client.postConsent(projectId));

  const { draft, guide } = await uploadDocuments(
    deps,
    projectId,
    values.draftFile,
    values.guideFile,
  );

  const run = await runStep("run", () =>
    deps.client.startRun(projectId, {
      draft_document_id: draft?.id ?? null,
      goal: values.goal.trim(),
      guide_document_id: guide?.id ?? null,
      ruleset_id: ruleset.id,
    }),
  );

  return { projectId, runId: run.run_id, warnings };
}
