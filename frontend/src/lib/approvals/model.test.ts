import assert from "node:assert/strict";
import test from "node:test";

import {
  DEMO_FIRST_NOTE,
  DEMO_OUTPUT_FILES,
  demoApprovalData,
} from "./demo";
import {
  approvalSubtitle,
  buildGate1Decisions,
  buildGate2Request,
  buildReadiness,
  canAuthorizeGate2,
  canOpenGate2Decision,
  canSubmitGate1,
  canUploadEndorsement,
  decisionBadge,
  editSummaryText,
  gate1SuccessMessage,
  gate2DialogSummary,
  isGate1Editable,
  listSummary,
  reviewerHint,
  stageCards,
  toggleDecisionAccepted,
} from "./model";
import { NOTE_MAX_CHARS } from "./validation";

const INITIAL = demoApprovalData("pengusul", "pengusul");
const REVIEWER = demoApprovalData("peninjau", "peninjau");
const SENT = demoApprovalData("terkirim", "peninjau");
const REJECTED = demoApprovalData("ditolak", "peninjau");

test("buildGate1Decisions_menyusun_keputusan_dengan_catatan_ternormalisasi", () => {
  const decisions = {
    ...INITIAL.decisions,
    "demo-approval-finding-02": {
      decision: "reject" as const,
      editedAction: null,
      note: "   ",
    },
    "demo-approval-finding-03": {
      decision: "edit" as const,
      editedAction: {
        action: "set_line_spacing" as const,
        params: { value: 1.75 },
      },
      note: "  Rapikan  ",
    },
  };
  const result = buildGate1Decisions(INITIAL.findings, decisions);
  assert.equal(result.ok, true);
  if (!result.ok) {
    return;
  }
  assert.deepEqual(result.decisions[0], {
    decision: "accept",
    finding_id: "demo-approval-finding-01",
    note: DEMO_FIRST_NOTE,
  });
  assert.deepEqual(result.decisions[1], {
    decision: "reject",
    finding_id: "demo-approval-finding-02",
    note: null,
  });
  assert.deepEqual(result.decisions[2], {
    decision: "edit",
    edited_payload: {
      action: "set_line_spacing",
      params: { value: 1.75 },
    },
    finding_id: "demo-approval-finding-03",
    note: "Rapikan",
  });
});

test("buildGate1Decisions_menolak_keputusan_kurang_dan_catatan_terlalu_panjang", () => {
  const missing = { ...INITIAL.decisions };
  delete missing["demo-approval-finding-01"];
  const missingResult = buildGate1Decisions(INITIAL.findings, missing);
  assert.equal(missingResult.ok, false);
  if (!missingResult.ok) {
    assert.match(missingResult.error, /belum diputuskan/);
  }
  const longResult = buildGate1Decisions(INITIAL.findings, {
    ...INITIAL.decisions,
    "demo-approval-finding-01": {
      decision: "accept",
      editedAction: null,
      note: "x".repeat(NOTE_MAX_CHARS + 1),
    },
  });
  assert.equal(longResult.ok, false);
  const editResult = buildGate1Decisions(INITIAL.findings, {
    ...INITIAL.decisions,
    "demo-approval-finding-03": {
      decision: "edit",
      editedAction: null,
      note: "",
    },
  });
  assert.equal(editResult.ok, false);
  assert.equal(buildGate1Decisions([], {}).ok, false);
});

test("toggleDecisionAccepted_beralih_antara_setuju_tolak_dan_membuang_suntingan", () => {
  const accepted = INITIAL.decisions["demo-approval-finding-03"];
  assert.ok(accepted);
  const rejected = toggleDecisionAccepted(accepted);
  assert.equal(rejected.decision, "reject");
  assert.equal(toggleDecisionAccepted(rejected).decision, "accept");
  const edited = toggleDecisionAccepted({
    decision: "edit",
    editedAction: { action: "set_line_spacing", params: { value: 1.5 } },
    note: "Catatan",
  });
  assert.equal(edited.decision, "reject");
  assert.equal(edited.editedAction, null);
  assert.equal(edited.note, "Catatan");
});

test("badge_dan_ringkasan_suntingan_mengikuti_keputusan", () => {
  assert.deepEqual(decisionBadge({ decision: "accept", editedAction: null, note: "" }), {
    label: "Disetujui",
    tone: "success",
  });
  assert.deepEqual(decisionBadge({ decision: "edit", editedAction: null, note: "" }), {
    label: "Diedit",
    tone: "primary",
  });
  assert.deepEqual(decisionBadge({ decision: "reject", editedAction: null, note: "" }), {
    label: "Ditolak",
    tone: "error",
  });
  assert.equal(
    editSummaryText({ action: "set_line_spacing", params: { value: 1.5 } }),
    "Atur spasi baris → 1,5",
  );
});

test("daftar_dan_kesiapan_menghitung_temuan_serta_halaman_pengesahan", () => {
  assert.equal(listSummary(INITIAL).text, "3 disetujui · 1 butuh berkas");
  assert.equal(listSummary(REVIEWER).text, "4 disetujui · 0 butuh berkas");
  const rejectedFinding = {
    ...INITIAL,
    decisions: {
      ...INITIAL.decisions,
      "demo-approval-finding-01": {
        decision: "reject" as const,
        editedAction: null,
        note: "",
      },
    },
  };
  assert.equal(
    listSummary(rejectedFinding).text,
    "2 disetujui · 1 ditolak · 1 butuh berkas",
  );
  assert.deepEqual(
    {
      complete: buildReadiness(INITIAL).complete,
      done: buildReadiness(INITIAL).requiredDone,
      total: buildReadiness(INITIAL).requiredTotal,
      referenceHeading: buildReadiness(INITIAL).referenceHeading,
      referenceText: buildReadiness(INITIAL).referenceText,
    },
    {
      complete: false,
      done: 3,
      referenceHeading: "Status 15 daftar pustaka",
      referenceText: "13 aman · 2 ditinjau",
      total: 4,
    },
  );
  assert.equal(buildReadiness(REVIEWER).complete, true);
});

test("subjudul_dan_kartu_tahap_mengikuti_skenario", () => {
  assert.match(approvalSubtitle(INITIAL), /tinjau perbandingan berkas lama dan baru/);
  assert.match(approvalSubtitle(REVIEWER), /giliran Peninjau mengesahkan berkas akhir v3/);
  assert.match(approvalSubtitle(SENT), /telah diotorisasi Peninjau/);
  assert.match(approvalSubtitle(REJECTED), /menolak pengiriman berkas akhir v3/);

  const initialStages = stageCards(INITIAL);
  assert.equal(initialStages[0]?.state, "active");
  assert.equal(initialStages[0]?.statusLabel, "Sedang ditinjau");
  assert.equal(initialStages[1]?.state, "pending");
  assert.equal(initialStages[1]?.statusLabel, "Menunggu Pengusul");

  const reviewerStages = stageCards(REVIEWER);
  assert.equal(reviewerStages[0]?.state, "done");
  assert.equal(reviewerStages[1]?.state, "active");
  assert.equal(stageCards(SENT)[1]?.state, "done");
  assert.equal(stageCards(REJECTED)[1]?.state, "rejected");
});

test("gerbang_1_hanya_untuk_pengusul_sebelum_tersimpan", () => {
  assert.equal(isGate1Editable(INITIAL), true);
  assert.equal(isGate1Editable(REVIEWER), false);
  assert.equal(isGate1Editable(demoApprovalData("pengusul", "peninjau")), false);
  assert.equal(canSubmitGate1(INITIAL, false), false);
  assert.equal(canSubmitGate1(INITIAL, true), true);
  assert.equal(canSubmitGate1(demoApprovalData("pengusul", "peninjau"), true), false);
});

test("otorisasi_gerbang_2_butuh_peran_peninjau_tertugas_dan_syarat_lengkap", () => {
  assert.equal(canOpenGate2Decision(REVIEWER), true);
  assert.equal(canOpenGate2Decision(INITIAL), false);
  assert.equal(canOpenGate2Decision(demoApprovalData("peninjau", "pengusul")), false);
  assert.equal(canOpenGate2Decision(SENT), false);
  assert.equal(canOpenGate2Decision(REJECTED), false);
  assert.equal(canAuthorizeGate2(REVIEWER, false), false);
  assert.equal(canAuthorizeGate2(REVIEWER, true), true);
  const unassigned = {
    ...REVIEWER,
    canAuthorizeReviewer: false,
    roleNotice: "Peninjau belum ditugaskan untuk proyek ini.",
  };
  assert.equal(canOpenGate2Decision(unassigned), false);
  assert.equal(reviewerHint(unassigned), "Peninjau belum ditugaskan untuk proyek ini.");
  assert.equal(
    reviewerHint(demoApprovalData("pengusul", "peninjau")),
    "Aktif setelah Pengusul menyimpan persetujuan tahap 1.",
  );
  assert.match(reviewerHint(INITIAL), /halaman pengesahan diunggah/);
  assert.equal(reviewerHint(REVIEWER), "Semua syarat terpenuhi. Siap disahkan ke Riwayat.");
  assert.equal(reviewerHint(SENT), "");
});

test("buildGate2Request_menegakkan_konfirmasi_dan_alasan_penolakan", () => {
  assert.equal(buildGate2Request(REVIEWER, false, "authorize", "").ok, false);
  const authorized = buildGate2Request(REVIEWER, true, "authorize", "  Siap kirim  ");
  assert.deepEqual(authorized, {
    input: { decision: "authorize", note: "Siap kirim" },
    ok: true,
  });
  const rejected = buildGate2Request(REVIEWER, false, "reject", "  Belum lengkap  ");
  assert.deepEqual(rejected, {
    input: { decision: "reject", note: "Belum lengkap" },
    ok: true,
  });
  const noReason = buildGate2Request(REVIEWER, true, "reject", "   ");
  assert.equal(noReason.ok, false);
  if (!noReason.ok) {
    assert.equal(noReason.error, "Tuliskan alasan penolakan pengiriman.");
  }
  assert.equal(
    buildGate2Request(REVIEWER, true, "authorize", "x".repeat(NOTE_MAX_CHARS + 1)).ok,
    false,
  );
  assert.equal(buildGate2Request(INITIAL, true, "authorize", "Siap").ok, false);
});

test("ringkasan_dialog_gerbang_2_dan_status_unggahan_pengesahan", () => {
  assert.deepEqual(gate2DialogSummary(REVIEWER), [
    { label: "Persetujuan Pengusul", value: "Dr. Rina Kusuma · 19.22 WIB" },
    { label: "Syarat wajib", value: "4 / 4 terpenuhi" },
    { label: "Berkas keluaran", value: DEMO_OUTPUT_FILES[0] },
  ]);
  assert.equal(canUploadEndorsement(INITIAL), true);
  assert.equal(canUploadEndorsement(SENT), false);
  assert.equal(canUploadEndorsement(REJECTED), false);
  assert.equal(canUploadEndorsement(REVIEWER), false);
});

test("pesan_sukses_gerbang_1_mengikuti_status_run", () => {
  assert.equal(
    gate1SuccessMessage("awaiting_gate2"),
    "Keputusan Gerbang 1 tersimpan. Menunggu otorisasi peninjau.",
  );
  assert.match(gate1SuccessMessage("running"), /agen melanjutkan pemeriksaan/);
  assert.match(gate1SuccessMessage("failed"), /tercatat/);
});
