import assert from "node:assert/strict";
import test from "node:test";

import { createDemoClient, DEMO_RULESETS } from "@/lib/new-project/demo";

test("demo rulesets expose four distinct schemes with proposal types", () => {
  assert.equal(DEMO_RULESETS.length, 4);
  const codes = new Set(DEMO_RULESETS.map((item) => item.scheme_code));
  assert.equal(codes.size, 4);
  for (const ruleset of DEMO_RULESETS) {
    assert.ok(ruleset.proposal_type);
  }
});

function rulesetOf(code: string) {
  const found = DEMO_RULESETS.find((item) => item.scheme_code === code);
  assert.ok(found, `missing demo ruleset ${code}`);
  return found;
}

test("demo ruleset counts and names follow the three proposal types", () => {
  assert.equal(rulesetOf("PDP-2026").rule_count, 10);
  assert.equal(rulesetOf("PT-2026").rule_count, 10);
  assert.equal(rulesetOf("PPS-2026").rule_count, 21);
  assert.equal(rulesetOf("PPS-2026").proposal_type, "pengabdian");
  assert.equal(
    rulesetOf("PPS-2026").name,
    "Pengabdian kepada Masyarakat (2026)",
  );
  assert.equal(rulesetOf("PD-2026").rule_count, 18);
  assert.equal(rulesetOf("PD-2026").proposal_type, "pendidikan");
  assert.equal(rulesetOf("PD-2026").name, "Pendidikan (2026)");
});

test("demo project can be created without scheme or deadline", async () => {
  const client = createDemoClient();

  const created = await client.createProject({
    institution: "Universitas Contoh",
    proposal_type: "penelitian",
    title: "Proposal Tanpa Skema",
  });

  assert.equal(created.title, "Proposal Tanpa Skema");
  assert.equal(created.scheme_code, "");
  assert.equal(created.scheme_name, "");
  assert.equal(created.deadline_at, null);
  assert.equal(created.proposal_type, "penelitian");
});
