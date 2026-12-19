import assert from "node:assert/strict";
import test from "node:test";

import { demoApprovalData } from "./demo";
import {
  withEndorsement,
  withFinalApprovalSubmitted,
  withFindingDecision,
  withRunStatus,
} from "./transitions";

const PENDING = demoApprovalData("menunggu");

test("withFinalApprovalSubmitted_menandai_persetujuan_tanpa_menghapus_keputusan", () => {
  const updated = withFinalApprovalSubmitted(
    PENDING,
    "completed",
    "11 Des 2026, 19.22 WIB",
  );
  assert.equal(updated.pendingApproval, false);
  assert.equal(updated.runStatus, "completed");
  assert.equal(updated.decidedAtLabel, "11 Des 2026, 19.22 WIB");
  assert.deepEqual(updated.decisions, PENDING.decisions);
  assert.equal(PENDING.pendingApproval, true);
});

test("withRunStatus_memperbarui_status_tanpa_mengubah_keputusan", () => {
  const failed = withRunStatus(PENDING, "failed");
  assert.equal(failed.runStatus, "failed");
  assert.deepEqual(failed.decisions, PENDING.decisions);
});

test("withFindingDecision_tidak_mengubah_objek_keputusan_lain", () => {
  const state = {
    decision: "reject" as const,
    editedAction: null,
    note: "Tidak sesuai",
  };
  const updated = withFindingDecision(
    PENDING,
    "demo-approval-finding-01",
    state,
  );
  assert.deepEqual(updated.decisions["demo-approval-finding-01"], state);
  assert.deepEqual(
    updated.decisions["demo-approval-finding-02"],
    PENDING.decisions["demo-approval-finding-02"],
  );
  assert.notEqual(PENDING.decisions["demo-approval-finding-01"], state);
});

test("withEndorsement_mengganti_keadaan_pengesahan", () => {
  const endorsement = {
    createdAt: "2026-12-11T12:30:00Z",
    filename: "pengesahan.pdf",
    note: "Siap",
    sizeBytes: 1024,
    uploaded: true,
    versionLabel: "v3",
  };
  const updated = withEndorsement(PENDING, endorsement);
  assert.deepEqual(updated.endorsement, endorsement);
  assert.equal(PENDING.endorsement.uploaded, false);
});
