import assert from "node:assert/strict";
import test from "node:test";

import { DEMO_RULESETS } from "@/lib/new-project/demo";

test("demo rulesets expose four distinct schemes with proposal types", () => {
  assert.equal(DEMO_RULESETS.length, 4);
  const codes = new Set(DEMO_RULESETS.map((item) => item.scheme_code));
  assert.equal(codes.size, 4);
  for (const ruleset of DEMO_RULESETS) {
    assert.ok(ruleset.proposal_type);
    assert.equal(ruleset.rule_count, 10);
  }
});
