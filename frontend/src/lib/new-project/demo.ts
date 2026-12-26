import type {
  CreateProjectInput,
  CreatedProject,
  RulesetSummary,
  StartRunResponse,
  UploadedDocument,
} from "@/lib/api/types";
import type { NewProjectClient } from "@/lib/new-project/submit";
import { DEMO_SCHEME_NAMES } from "@/lib/demoSchemes";
import {
  DEMO_PROJECT,
  DEMO_PROJECT_ID,
  DEMO_RUN_ID,
} from "@/lib/tracking/demo";

const DEMO_CREATED_AT = "2026-12-14T08:00:00Z";
const DEMO_CONSENT_AT = "2026-12-14T08:01:00Z";
const DEMO_RETENTION_AT = "2026-12-21T08:01:00Z";

export const DEMO_RULESETS: RulesetSummary[] = [
  {
    deadline_at: "2026-12-31T16:59:00Z",
    deadline_label: "31 Des 2026, 23.59 WIB",
    id: "demo-ruleset-pdp-2026",
    institution: "Kemendikbudristek",
    name: DEMO_SCHEME_NAMES["PDP-2026"],
    proposal_type: "penelitian",
    rule_count: 10,
    scheme_code: "PDP-2026",
    version: 1,
    year: 2026,
  },
  {
    deadline_at: "2026-11-30T16:59:00Z",
    deadline_label: "30 Nov 2026, 23.59 WIB",
    id: "demo-ruleset-pt-2026",
    institution: "BRIN",
    name: DEMO_SCHEME_NAMES["PT-2026"],
    proposal_type: "penelitian",
    rule_count: 10,
    scheme_code: "PT-2026",
    version: 1,
    year: 2026,
  },
  {
    deadline_at: "2026-10-31T16:59:00Z",
    deadline_label: "31 Okt 2026, 23.59 WIB",
    id: "demo-ruleset-pps-2026",
    institution: "LPP Universitas",
    name: DEMO_SCHEME_NAMES["PPS-2026"],
    proposal_type: "pengabdian",
    rule_count: 21,
    scheme_code: "PPS-2026",
    version: 1,
    year: 2026,
  },
  {
    deadline_at: "2026-09-30T16:59:00Z",
    deadline_label: "30 Sep 2026, 23.59 WIB",
    id: "demo-ruleset-pd-2026",
    institution: "Kemendikbudristek",
    name: DEMO_SCHEME_NAMES["PD-2026"],
    proposal_type: "pendidikan",
    rule_count: 18,
    scheme_code: "PD-2026",
    version: 1,
    year: 2026,
  },
];

function mimeTypeOf(filename: string): string {
  return filename.toLowerCase().endsWith(".pdf")
    ? "application/pdf"
    : "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
}

function toDemoProject(input: CreateProjectInput): CreatedProject {
  return {
    ...DEMO_PROJECT,
    catatan_open: 0,
    data_consent_at: null,
    deadline_at: input.deadline_at ?? null,
    deadline_label: null,
    days_remaining_wib: null,
    id: DEMO_PROJECT_ID,
    institution: input.institution,
    latest_run_id: null,
    penggugur_open: 0,
    proposal_type: input.proposal_type,
    readiness_score: null,
    retention_expires_at: null,
    scheme_code: input.scheme_code ?? "",
    scheme_name: input.scheme_name ?? "",
    status: "draft",
    title: input.title,
    warnings: [],
  };
}

function toDemoDocument(
  projectId: string,
  kind: "guide" | "draft",
  file: File,
  versionLabel: string | null,
): UploadedDocument {
  return {
    created_at: DEMO_CREATED_AT,
    id: `demo-${kind}-document`,
    kind,
    mime_type: mimeTypeOf(file.name),
    original_filename: file.name,
    project_id: projectId,
    sha256: "0".repeat(64),
    size_bytes: file.size,
    storage_key: `projects/${projectId}/${kind}/${file.name}`,
    version_label: versionLabel,
  };
}

/** Klien demo sintetis: alur 2.8 dapat dicoba tanpa backend. */
export function createDemoClient(): NewProjectClient {
  return {
    async createProject(input) {
      return toDemoProject(input);
    },
    async postConsent() {
      return {
        data_consent_at: DEMO_CONSENT_AT,
        retention_expires_at: DEMO_RETENTION_AT,
      };
    },
    async uploadDocument(projectId, input) {
      return toDemoDocument(
        projectId,
        input.kind === "guide" ? "guide" : "draft",
        input.file,
        input.versionLabel ?? null,
      );
    },
    async startRun() {
      const response: StartRunResponse = {
        created_at: DEMO_CREATED_AT,
        run_id: DEMO_RUN_ID,
        status: "queued",
      };
      return response;
    },
  };
}

export function createDemoIdempotencyKey(): () => string {
  let counter = 0;
  return () => {
    counter += 1;
    return `demo-idempotency-${counter}`;
  };
}
