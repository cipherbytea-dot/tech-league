import assert from "node:assert/strict";
import test from "node:test";

import type { RulesetSummary } from "@/lib/api/types";
import { MAX_GOAL_CHARS, MAX_UPLOAD_BYTES } from "@/lib/new-project/constants";
import {
  validateNewProject,
  type NewProjectFormValues,
} from "@/lib/new-project/validation";

const RULESET: RulesetSummary = {
  deadline_at: "2026-12-31T16:59:00Z",
  deadline_label: "31 Des 2026, 23.59 WIB",
  id: "ruleset-1",
  institution: "Kemendikbudristek",
  name: "Penelitian Dosen Pemula (2026)",
  rule_count: 24,
  scheme_code: "PDP-2026",
  version: 1,
  year: 2026,
};

function makeValues(
  overrides: Partial<NewProjectFormValues> = {},
): NewProjectFormValues {
  return {
    citationStyle: "apa",
    consent: true,
    draftFile: { name: "proposal_v1.docx", size: 184320 },
    goal: "Periksa proposal saya terhadap panduan ini.",
    guideFile: null,
    schemeCode: "PDP-2026",
    proposalType: "penelitian",
    title: "Proposal PDP 2026",
    ...overrides,
  };
}

test("valid form produces no errors", () => {
  const result = validateNewProject(makeValues(), RULESET);

  assert.deepEqual(result.errors, {});
  assert.equal(result.valid, true);
});

test("blank title is rejected", () => {
  const result = validateNewProject(makeValues({ title: "   " }), RULESET);

  assert.equal(result.errors.title, "Nama proyek wajib diisi.");
  assert.equal(result.valid, false);
});

test("title longer than 200 characters is rejected", () => {
  const result = validateNewProject(
    makeValues({ title: "a".repeat(201) }),
    RULESET,
  );

  assert.match(result.errors.title ?? "", /maksimal 200/);
});

test("title of exactly 200 characters is accepted", () => {
  const result = validateNewProject(
    makeValues({ title: "a".repeat(200) }),
    RULESET,
  );

  assert.equal(result.errors.title, undefined);
});

test("empty scheme is rejected", () => {
  const result = validateNewProject(makeValues({ schemeCode: "" }), RULESET);

  assert.equal(result.errors.schemeCode, "Pilih skema proposal.");
});

test("scheme without matching ruleset is rejected", () => {
  const result = validateNewProject(
    makeValues({ schemeCode: "PKM-2026" }),
    RULESET,
  );

  assert.match(result.errors.schemeCode ?? "", /belum tersedia/);
});

test("ruleset without deadline blocks submission", () => {
  const result = validateNewProject(makeValues(), {
    ...RULESET,
    deadline_at: "",
  });

  assert.match(result.errors.form ?? "", /Tenggat skema ini belum tersedia/);
});

test("missing draft is rejected", () => {
  const result = validateNewProject(makeValues({ draftFile: null }), RULESET);

  assert.equal(result.errors.draftFile, "Draf proposal wajib diunggah.");
});

test("draft with unsupported extension is rejected", () => {
  const result = validateNewProject(
    makeValues({ draftFile: { name: "proposal.txt", size: 1024 } }),
    RULESET,
  );

  assert.match(result.errors.draftFile ?? "", /Word \(\.docx\) atau PDF/);
});

test("draft above the upload limit is rejected", () => {
  const result = validateNewProject(
    makeValues({
      draftFile: { name: "proposal.pdf", size: MAX_UPLOAD_BYTES + 1 },
    }),
    RULESET,
  );

  assert.match(result.errors.draftFile ?? "", /melebihi 10 MB/);
});

test("empty file is rejected", () => {
  const result = validateNewProject(
    makeValues({ draftFile: { name: "proposal.docx", size: 0 } }),
    RULESET,
  );

  assert.match(result.errors.draftFile ?? "", /kosong/);
});

test("guide file is optional and may be omitted", () => {
  const result = validateNewProject(makeValues({ guideFile: null }), RULESET);

  assert.equal(result.errors.guideFile, undefined);
  assert.equal(result.valid, true);
});

test("unsupported guide file is reported on its own field", () => {
  const result = validateNewProject(
    makeValues({ guideFile: { name: "panduan.doc", size: 2048 } }),
    RULESET,
  );

  assert.match(result.errors.guideFile ?? "", /Panduan proposal/);
  assert.equal(result.errors.draftFile, undefined);
});

test("blank goal is rejected", () => {
  const result = validateNewProject(makeValues({ goal: " " }), RULESET);

  assert.equal(result.errors.goal, "Tujuan pemeriksaan wajib diisi.");
});

test("goal longer than 1000 characters is rejected", () => {
  const result = validateNewProject(
    makeValues({ goal: "a".repeat(MAX_GOAL_CHARS + 1) }),
    RULESET,
  );

  assert.match(result.errors.goal ?? "", /maksimal 1000/);
});

test("unchecked consent is rejected", () => {
  const result = validateNewProject(makeValues({ consent: false }), RULESET);

  assert.equal(
    result.errors.consent,
    "Persetujuan pemrosesan data wajib dicentang.",
  );
  assert.equal(result.valid, false);
});

test("consent error disappears once the box is checked", () => {
  const result = validateNewProject(makeValues({ consent: true }), RULESET);

  assert.equal(result.errors.consent, undefined);
});
