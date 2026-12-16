import assert from "node:assert/strict";
import test from "node:test";

import { demoApprovalData } from "./demo";
import {
  withEndorsement,
  withFindingDecision,
  withGate1Submitted,
  withGate2Authorized,
  withGate2Rejected,
} from "./transitions";

const INITIAL = demoApprovalData("pengusul", "pengusul");

test("withGate1Submitted_menandai_gerbang_1_tanpa_menghapus_keputusan", () => {
  const updated = withGate1Submitted(INITIAL, "11 Des 2026, 19.22 WIB");
  assert.equal(updated.gate1Submitted, true);
  assert.equal(updated.gate1SubmittedLabel, "11 Des 2026, 19.22 WIB");
  assert.deepEqual(updated.decisions, INITIAL.decisions);
  assert.equal(INITIAL.gate1Submitted, false);
});

test("withFindingDecision_tidak_mengubah_objek_keputusan_lain", () => {
  const state = {
    decision: "reject" as const,
    editedAction: null,
    note: "Tidak sesuai",
  };
  const updated = withFindingDecision(
    INITIAL,
    "demo-approval-finding-01",
    state,
  );
  assert.deepEqual(updated.decisions["demo-approval-finding-01"], state);
  assert.deepEqual(
    updated.decisions["demo-approval-finding-02"],
    INITIAL.decisions["demo-approval-finding-02"],
  );
  assert.notEqual(
    INITIAL.decisions["demo-approval-finding-01"],
    state,
  );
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
  const updated = withEndorsement(INITIAL, endorsement);
  assert.deepEqual(updated.endorsement, endorsement);
  assert.equal(INITIAL.endorsement.uploaded, false);
});

test("withGate2Authorized_memakai_paket_bawaan_atau_paket_baru", () => {
  const reviewer = demoApprovalData("peninjau", "peninjau");
  const authorized = withGate2Authorized(reviewer, {
    label: "11 Des 2026, 20.05 WIB",
  });
  assert.equal(authorized.gate2Authorized, true);
  assert.equal(authorized.gate2Rejected, false);
  assert.equal(authorized.gate2AuthorizedLabel, "11 Des 2026, 20.05 WIB");
  assert.equal(authorized.finalPackage, reviewer.finalPackage);
  const withPackage = withGate2Authorized(reviewer, {
    finalPackage: {
      filename: "paket_v3.zip",
      sha256: "abc",
      size_bytes: 10,
    },
    label: null,
    outputFiles: ["Proposal_v3.docx"],
  });
  assert.equal(withPackage.finalPackage?.filename, "paket_v3.zip");
  assert.deepEqual(withPackage.outputFiles, ["Proposal_v3.docx"]);
});

test("withGate2Rejected_menghentikan_otorisasi_dan_mengosongkan_paket", () => {
  const reviewer = demoApprovalData("peninjau", "peninjau");
  const rejected = withGate2Rejected(reviewer);
  assert.equal(rejected.gate2Rejected, true);
  assert.equal(rejected.gate2Authorized, false);
  assert.equal(rejected.gate2AuthorizedLabel, null);
  assert.equal(rejected.finalPackage, null);
});
