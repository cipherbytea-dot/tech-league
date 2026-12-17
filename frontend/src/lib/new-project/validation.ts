import type {
  CitationStyle,
  ProposalType,
  RulesetSummary,
} from "@/lib/api/types";
import {
  ACCEPTED_UPLOAD_EXTENSIONS,
  MAX_GOAL_CHARS,
  MAX_TITLE_CHARS,
  MAX_UPLOAD_BYTES,
  MAX_UPLOAD_MB,
} from "@/lib/new-project/constants";

export interface UploadCandidate {
  name: string;
  size: number;
}

/**
 * Bentuk nilai formulir yang divalidasi. Sengaja struktural agar uji tidak
 * perlu membuat berkas biner, sedangkan formulir mengirim `File` sungguhan.
 */
export interface NewProjectFormValues {
  title: string;
  schemeCode: string;
  proposalType: ProposalType;
  citationStyle: CitationStyle;
  guideFile: UploadCandidate | null;
  draftFile: UploadCandidate | null;
  goal: string;
  consent: boolean;
}

export type NewProjectField =
  | "title"
  | "schemeCode"
  | "proposalType"
  | "citationStyle"
  | "guideFile"
  | "draftFile"
  | "goal"
  | "consent"
  | "form";

export type NewProjectErrors = Partial<Record<NewProjectField, string>>;

export interface ValidationResult {
  errors: NewProjectErrors;
  valid: boolean;
}

const EXTENSION_PATTERN = /(\.[a-z0-9]+)$/i;

function extensionOf(filename: string): string {
  const match = EXTENSION_PATTERN.exec(filename.trim());
  return match?.[1]?.toLowerCase() ?? "";
}

function fileError(file: UploadCandidate, label: string): string | null {
  if (file.size === 0) {
    return `${label} kosong. Pilih berkas lain.`;
  }
  if (!ACCEPTED_UPLOAD_EXTENSIONS.includes(extensionOf(file.name))) {
    return `${label} harus berformat Word (.docx) atau PDF.`;
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return `${label} melebihi ${MAX_UPLOAD_MB} MB.`;
  }
  return null;
}

/**
 * Memeriksa formulir tanpa jaringan. Aturan tenggat mengikuti kontrak 1.0.11:
 * proyek wajib punya `deadline_at`, dan nilainya diambil dari pustaka aturan.
 */
export function validateNewProject(
  values: NewProjectFormValues,
  ruleset: RulesetSummary | null,
): ValidationResult {
  const errors: NewProjectErrors = {};

  const title = values.title.trim();
  if (!title) {
    errors.title = "Nama proyek wajib diisi.";
  } else if (title.length > MAX_TITLE_CHARS) {
    errors.title = `Nama proyek maksimal ${MAX_TITLE_CHARS} karakter.`;
  }

  if (!values.schemeCode) {
    errors.schemeCode = "Pilih skema proposal.";
  } else if (!ruleset || ruleset.scheme_code !== values.schemeCode) {
    errors.schemeCode = "Skema proposal belum tersedia di pustaka aturan.";
  } else if (!ruleset.deadline_at) {
    errors.form =
      "Tenggat skema ini belum tersedia. Hubungi pengelola aturan sebelum memulai pemeriksaan.";
  }

  if (!values.proposalType) {
    errors.proposalType = "Pilih jenis proposal.";
  }

  if (!values.draftFile) {
    errors.draftFile = "Draf proposal wajib diunggah.";
  } else {
    const problem = fileError(values.draftFile, "Draf proposal");
    if (problem) {
      errors.draftFile = problem;
    }
  }

  if (values.guideFile) {
    const problem = fileError(values.guideFile, "Panduan proposal");
    if (problem) {
      errors.guideFile = problem;
    }
  }

  const goal = values.goal.trim();
  if (!goal) {
    errors.goal = "Tujuan pemeriksaan wajib diisi.";
  } else if (goal.length > MAX_GOAL_CHARS) {
    errors.goal = `Tujuan pemeriksaan maksimal ${MAX_GOAL_CHARS} karakter.`;
  }

  if (!values.consent) {
    errors.consent = "Persetujuan pemrosesan data wajib dicentang.";
  }

  return { errors, valid: Object.keys(errors).length === 0 };
}
