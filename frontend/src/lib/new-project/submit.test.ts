import assert from "node:assert/strict";
import test from "node:test";

import { ApiError } from "@/lib/api/client";
import type {
  CreateProjectInput,
  RulesetSummary,
  UploadDocumentInput,
} from "@/lib/api/types";
import type { NewProjectForm, NewProjectClient } from "@/lib/new-project/submit";
import {
  describeApiError,
  SubmitStepError,
  submitNewProject,
} from "@/lib/new-project/submit";
import { DEMO_SCHEME_NAMES } from "@/lib/demoSchemes";
import { DEMO_PROJECT } from "@/lib/tracking/demo";

const RULESET: RulesetSummary = {
  deadline_at: null,
  deadline_label: null,
  id: "ruleset-1",
  institution: "Kemendikbudristek",
  name: DEMO_SCHEME_NAMES["PDP-2026"],
  proposal_type: "penelitian",
  rule_count: 24,
  scheme_code: "PDP-2026",
  version: 1,
  year: 2026,
};

const CREATED = {
  ...DEMO_PROJECT,
  id: "project-1",
  title: "Proposal PDP 2026",
  status: "draft" as const,
  latest_run_id: null,
  data_consent_at: null,
  retention_expires_at: null,
  warnings: [],
};

function makeGuideFile(): File {
  return new File(["panduan"], "panduan_proposal.pdf", {
    type: "application/pdf",
  });
}

function makeDraftFile(): File {
  return new File(["draf"], "proposal_v1.docx", {
    type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  });
}

function makeValues(overrides: Partial<NewProjectForm> = {}): NewProjectForm {
  return {
    consent: true,
    draftFile: makeDraftFile(),
    goal: "  Periksa proposal saya.  ",
    guideFile: makeGuideFile(),
    proposalType: "penelitian",
    title: "  Proposal PDP 2026  ",
    ...overrides,
  };
}

interface FakeClientOptions {
  failUploadKind?: "guide" | "draft";
  duplicateKind?: "guide" | "draft";
}

function makeClient(options: FakeClientOptions = {}) {
  const calls: string[] = [];
  const createdInputs: CreateProjectInput[] = [];

  const client: NewProjectClient = {
    async createProject(input) {
      calls.push(`create:${input.scheme_code ?? "-"}:${input.citation_style ?? "-"}`);
      createdInputs.push(input);
      return CREATED;
    },
    async postConsent(projectId) {
      calls.push(`consent:${projectId}`);
      return {
        data_consent_at: "2026-12-14T08:01:00Z",
        retention_expires_at: "2026-12-21T08:01:00Z",
      };
    },
    async uploadDocument(projectId, input: UploadDocumentInput) {
      const kind = input.kind === "guide" ? "guide" : "draft";
      calls.push(`upload:${kind}:${input.versionLabel ?? "-"}`);
      if (options.failUploadKind === kind) {
        throw new ApiError(422, "FILE_UNREADABLE", "Berkas tidak terbaca.");
      }
      if (options.duplicateKind === kind) {
        throw new ApiError(409, "DUPLICATE_DOCUMENT", "Sudah ada.");
      }
      return {
        created_at: "2026-12-14T08:02:00Z",
        id: `doc-${kind}`,
        kind,
        mime_type: input.file.type,
        original_filename: input.file.name,
        project_id: projectId,
        sha256: "a".repeat(64),
        size_bytes: input.file.size,
        storage_key: `projects/${projectId}/${kind}/${input.file.name}`,
        version_label: input.versionLabel ?? null,
      };
    },
    async startRun(projectId, input) {
      calls.push(
        `run:${input.ruleset_id}:${input.guide_document_id ?? "null"}:${
          input.draft_document_id ?? "null"
        }`,
      );
      return {
        created_at: "2026-12-14T08:03:00Z",
        run_id: "run-1",
        status: "queued",
      };
    },
  };

  return { calls, client, createdInputs };
}

function makeDeps(client: NewProjectClient) {
  let counter = 0;
  return {
    client,
    makeIdempotencyKey: () => {
      counter += 1;
      return `key-${counter}`;
    },
  };
}

test("happy path runs project, consent, guide, draft, then run in order", async () => {
  const fake = makeClient();

  const result = await submitNewProject(
    makeValues(),
    RULESET,
    makeDeps(fake.client),
  );

  assert.deepEqual(fake.calls, [
    "create:-:-",
    "consent:project-1",
    "upload:guide:-",
    "upload:draft:v1",
    "run:ruleset-1:doc-guide:doc-draft",
  ]);
  assert.equal(result.projectId, "project-1");
  assert.equal(result.runId, "run-1");
});

test("project input only sends title, institution, and proposal type", async () => {
  const fake = makeClient();

  await submitNewProject(makeValues(), RULESET, makeDeps(fake.client));

  assert.deepEqual(fake.createdInputs[0], {
    institution: "Kemendikbudristek",
    proposal_type: "penelitian",
    title: "Proposal PDP 2026",
  });
  assert.equal("deadline_at" in (fake.createdInputs[0] ?? {}), false);
  assert.equal("scheme_code" in (fake.createdInputs[0] ?? {}), false);
  assert.equal("scheme_name" in (fake.createdInputs[0] ?? {}), false);
  assert.equal("citation_style" in (fake.createdInputs[0] ?? {}), false);
});

test("submission succeeds when ruleset has no deadline", async () => {
  const fake = makeClient();

  const result = await submitNewProject(
    makeValues(),
    { ...RULESET, deadline_at: null, deadline_label: null },
    makeDeps(fake.client),
  );

  assert.equal(result.projectId, "project-1");
  assert.equal(fake.calls.at(-1), "run:ruleset-1:doc-guide:doc-draft");
});

test("guide upload is skipped when no guide file is chosen", async () => {
  const fake = makeClient();

  await submitNewProject(
    makeValues({ guideFile: null }),
    RULESET,
    makeDeps(fake.client),
  );

  assert.deepEqual(fake.calls, [
    "create:-:-",
    "consent:project-1",
    "upload:draft:v1",
    "run:ruleset-1:null:doc-draft",
  ]);
});

test("existing project id skips creation but still consents and uploads", async () => {
  const fake = makeClient();

  const result = await submitNewProject(
    makeValues(),
    RULESET,
    makeDeps(fake.client),
    "project-existing",
  );

  assert.deepEqual(fake.calls, [
    "consent:project-existing",
    "upload:guide:-",
    "upload:draft:v1",
    "run:ruleset-1:doc-guide:doc-draft",
  ]);
  assert.equal(result.projectId, "project-existing");
});

test("draft upload failure stops before starting the run", async () => {
  const fake = makeClient({ failUploadKind: "draft" });

  await assert.rejects(
    submitNewProject(makeValues(), RULESET, makeDeps(fake.client)),
    (error: unknown) => {
      assert.ok(error instanceof SubmitStepError);
      assert.equal(error.step, "draft");
      assert.match(error.message, /tidak dapat dibaca/i);
      return true;
    },
  );
  assert.equal(
    fake.calls.some((call) => call.startsWith("run:")),
    false,
  );
});

test("duplicate document is tolerated and the flow continues", async () => {
  const fake = makeClient({ duplicateKind: "draft" });

  const result = await submitNewProject(
    makeValues(),
    RULESET,
    makeDeps(fake.client),
  );

  assert.equal(fake.calls.at(-1), "run:ruleset-1:doc-guide:null");
  assert.equal(result.runId, "run-1");
});

test("guide upload failure is reported on the guide step", async () => {
  const fake = makeClient({ failUploadKind: "guide" });

  await assert.rejects(
    submitNewProject(makeValues(), RULESET, makeDeps(fake.client)),
    (error: unknown) => {
      assert.ok(error instanceof SubmitStepError);
      assert.equal(error.step, "guide");
      return true;
    },
  );
});

test("duplicate project creation is avoided after a failed upload", async () => {
  const fake = makeClient({ failUploadKind: "draft" });
  const deps = makeDeps(fake.client);
  let createdId: string | null = null;

  await assert.rejects(
    submitNewProject(makeValues(), RULESET, {
      ...deps,
      onProjectCreated: (id) => {
        createdId = id;
      },
    }),
  );

  assert.equal(createdId, "project-1");

  // Percobaan ulang memakai proyek yang sudah dibuat; tidak ada create kedua.
  const retryFake = makeClient();
  await submitNewProject(
    makeValues(),
    RULESET,
    makeDeps(retryFake.client),
    createdId,
  );

  assert.equal(
    retryFake.calls.some((call) => call.startsWith("create:")),
    false,
  );
  assert.deepEqual(retryFake.calls[0], "consent:project-1");
});

test("describeApiError maps data policy restriction", () => {
  const message = describeApiError(
    new ApiError(403, "DATA_POLICY_RESTRICTED", "Ditolak."),
    "draft",
  );

  assert.match(message, /data sintetis/);
});

test("describeApiError maps a missing endpoint to the failed step", () => {
  const message = describeApiError(
    new ApiError(404, "NOT_FOUND", "Not Found"),
    "run",
  );

  assert.match(message, /belum menyediakan layanan memulai pemeriksaan/);
});

test("describeApiError keeps server validation messages", () => {
  const message = describeApiError(
    new ApiError(400, "VALIDATION_ERROR", "Medan title wajib diisi."),
    "project",
  );

  assert.equal(message, "Medan title wajib diisi.");
});
