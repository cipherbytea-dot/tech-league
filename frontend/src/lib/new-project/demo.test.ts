import assert from "node:assert/strict";
import test from "node:test";

import { createDemoClient, DEMO_RULESETS } from "@/lib/new-project/demo";

test("demo rulesets expose four distinct schemes with proposal types", () => {
  assert.equal(DEMO_RULESETS.length, 4);
  const codes = new Set(DEMO_RULESETS.map((item) => item.scheme_code));
  assert.equal(codes.size, 4);
  for (const ruleset of DEMO_RULESETS) {
    assert.ok(ruleset.proposal_type);
    assert.equal(ruleset.rule_count, 10);
  }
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
