import assert from "node:assert/strict";
import test from "node:test";

import type { RunStatus } from "@/lib/api/types";

import { isAuditWorkspaceStatus } from "./status";

test("isAuditWorkspaceStatus_false_sebelum_status_dikenal", () => {
  assert.equal(isAuditWorkspaceStatus(null), false);
});

test("isAuditWorkspaceStatus_false_untuk_antre_dan_berjalan", () => {
  const streaming: RunStatus[] = ["queued", "running"];
  for (const status of streaming) {
    assert.equal(isAuditWorkspaceStatus(status), false, status);
  }
});

test("isAuditWorkspaceStatus_true_untuk_gerbang_dan_status_akhir", () => {
  const audit: RunStatus[] = [
    "awaiting_gate1",
    "awaiting_gate2",
    "completed",
    "rejected",
    "failed",
    "cancelled",
  ];
  for (const status of audit) {
    assert.equal(isAuditWorkspaceStatus(status), true, status);
  }
});
