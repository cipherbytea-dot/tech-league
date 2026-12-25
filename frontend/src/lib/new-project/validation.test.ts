import assert from "node:assert/strict";
import test from "node:test";

import { MAX_GOAL_CHARS, MAX_UPLOAD_BYTES } from "@/lib/new-project/constants";
import {
  validateNewProject,
  type NewProjectFormValues,
} from "@/lib/new-project/validation";

function makeValues(
  overrides: Partial<NewProjectFormValues> = {},
): NewProjectFormValues {
  return {
    consent: true,
    draftFile: { name: "proposal_v1.docx", size: 184320 },
    goal: "Periksa proposal saya terhadap panduan ini.",
    guideFile: null,
    proposalType: "penelitian",
    title: "Proposal PDP 2026",
    ...overrides,
  };
}

test("valid form produces no errors", () => {
  const result = validateNewProject(makeValues());

  assert.deepEqual(result.errors, {});
  assert.equal(result.valid, true);
});

test("form without scheme or citation style is valid", () => {
  const result = validateNewProject(makeValues());

  assert.equal(result.valid, true);
  assert.equal("schemeCode" in result.errors, false);
  assert.equal("citationStyle" in result.errors, false);
});

test("blank title is rejected", () => {
  const result = validateNewProject(makeValues({ title: "   " }));

  assert.equal(result.errors.title, "Nama proyek wajib diisi.");
  assert.equal(result.valid, false);
});

test("title longer than 200 characters is rejected", () => {
  const result = validateNewProject(
    makeValues({ title: "a".repeat(201) }),
  );

  assert.match(result.errors.title ?? "", /maksimal 200/);
});

test("title of exactly 200 characters is accepted", () => {
  const result = validateNewProject(
    makeValues({ title: "a".repeat(200) }),
  );

  assert.equal(result.errors.title, undefined);
});

test("missing draft is rejected", () => {
  const result = validateNewProject(makeValues({ draftFile: null }));

  assert.equal(result.errors.draftFile, "Draf proposal wajib diunggah.");
});

test("draft with unsupported extension is rejected", () => {
  const result = validateNewProject(
    makeValues({ draftFile: { name: "proposal.txt", size: 1024 } }),
  );

  assert.match(result.errors.draftFile ?? "", /Word \(\.docx\) atau PDF/);
});

test("draft above the upload limit is rejected", () => {
  const result = validateNewProject(
    makeValues({
      draftFile: { name: "proposal.pdf", size: MAX_UPLOAD_BYTES + 1 },
    }),
  );

  assert.match(result.errors.draftFile ?? "", /melebihi 10 MB/);
});

test("empty file is rejected", () => {
  const result = validateNewProject(
    makeValues({ draftFile: { name: "proposal.docx", size: 0 } }),
  );

  assert.match(result.errors.draftFile ?? "", /kosong/);
});

test("guide file is optional and may be omitted", () => {
  const result = validateNewProject(makeValues({ guideFile: null }));

  assert.equal(result.errors.guideFile, undefined);
  assert.equal(result.valid, true);
});

test("unsupported guide file is reported on its own field", () => {
  const result = validateNewProject(
    makeValues({ guideFile: { name: "panduan.doc", size: 2048 } }),
  );

  assert.match(result.errors.guideFile ?? "", /Panduan proposal/);
  assert.equal(result.errors.draftFile, undefined);
});

test("blank goal is rejected", () => {
  const result = validateNewProject(makeValues({ goal: " " }));

  assert.equal(result.errors.goal, "Tujuan pemeriksaan wajib diisi.");
});

test("goal longer than 1000 characters is rejected", () => {
  const result = validateNewProject(
    makeValues({ goal: "a".repeat(MAX_GOAL_CHARS + 1) }),
  );

  assert.match(result.errors.goal ?? "", /maksimal 1000/);
});

test("unchecked consent is rejected", () => {
  const result = validateNewProject(makeValues({ consent: false }));

  assert.equal(
    result.errors.consent,
    "Persetujuan pemrosesan data wajib dicentang.",
  );
  assert.equal(result.valid, false);
});

test("consent error disappears once the box is checked", () => {
  const result = validateNewProject(makeValues({ consent: true }));

  assert.equal(result.errors.consent, undefined);
});
