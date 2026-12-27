import assert from "node:assert/strict";
import test from "node:test";

import {
  DEMO_FIRST_NOTE,
  DEMO_OUTPUT_FILES,
  demoApprovalData,
} from "./demo";
import {
  automaticDecisionFromAudit,
  approvalSubtitle,
  buildFinalApprovalDecisions,
  buildReadiness,
  bulkAcceptDecisions,
  canApproveAllLegacy,
  canSubmitConfirmedFinalApproval,
  canSubmitFinalApproval,
  canUploadEndorsement,
  decisionBadge,
  editSummaryText,
  finalApprovalResponseNotice,
  finalApprovalSuccessMessage,
  isDecisionsEditable,
  listSummary,
  severityLabel,
  severityTone,
  toggleDecisionAccepted,
} from "./model";
import { NOTE_MAX_CHARS } from "./validation";

const PENDING = demoApprovalData("menunggu");
const SENT = demoApprovalData("terkirim");

test("buildFinalApprovalDecisions_menyusun_keputusan_dengan_catatan_ternormalisasi", () => {
  const decisions = {
    ...PENDING.decisions,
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
  const result = buildFinalApprovalDecisions(PENDING.findings, decisions);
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

test("buildFinalApprovalDecisions_mengizinkan_daftar_temuan_kosong", () => {
  assert.deepEqual(buildFinalApprovalDecisions([], {}), {
    decisions: [],
    ok: true,
  });
});

test("buildFinalApprovalDecisions_menolak_keputusan_kurang_dan_catatan_terlalu_panjang", () => {
  const missing = { ...PENDING.decisions };
  delete missing["demo-approval-finding-01"];
  const missingResult = buildFinalApprovalDecisions(PENDING.findings, missing);
  assert.equal(missingResult.ok, false);
  if (!missingResult.ok) {
    assert.match(missingResult.error, /belum diputuskan/);
  }
  const longResult = buildFinalApprovalDecisions(PENDING.findings, {
    ...PENDING.decisions,
    "demo-approval-finding-01": {
      decision: "accept",
      editedAction: null,
      note: "x".repeat(NOTE_MAX_CHARS + 1),
    },
  });
  assert.equal(longResult.ok, false);
  const editResult = buildFinalApprovalDecisions(PENDING.findings, {
    ...PENDING.decisions,
    "demo-approval-finding-03": {
      decision: "edit",
      editedAction: null,
      note: "",
    },
  });
  assert.equal(editResult.ok, false);
});

test("toggleDecisionAccepted_beralih_antara_setuju_tolak_dan_membuang_suntingan", () => {
  const accepted = PENDING.decisions["demo-approval-finding-03"];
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
  assert.deepEqual(
    decisionBadge({ decision: "accept", editedAction: null, note: "" }),
    { label: "Disetujui", tone: "success" },
  );
  assert.deepEqual(
    decisionBadge({ decision: "edit", editedAction: null, note: "" }),
    { label: "Diedit", tone: "primary" },
  );
  assert.deepEqual(
    decisionBadge({ decision: "reject", editedAction: null, note: "" }),
    { label: "Ditolak", tone: "error" },
  );
  assert.equal(
    editSummaryText({ action: "set_line_spacing", params: { value: 1.5 } }),
    "Atur spasi baris → 1,5",
  );
});

test("daftar_dan_kesiapan_menghitung_temuan_tanpa_syarat_pengesahan", () => {
  assert.equal(listSummary(PENDING).text, "3 disetujui");
  const rejectedFinding = {
    ...PENDING,
    decisions: {
      ...PENDING.decisions,
      "demo-approval-finding-01": {
        decision: "reject" as const,
        editedAction: null,
        note: "",
      },
    },
  };
  assert.equal(
    listSummary(rejectedFinding).text,
    "2 disetujui · 1 ditolak",
  );
  assert.deepEqual(
    {
      complete: buildReadiness(PENDING).complete,
      done: buildReadiness(PENDING).requiredDone,
      total: buildReadiness(PENDING).requiredTotal,
      referenceHeading: buildReadiness(PENDING).referenceHeading,
      referenceText: buildReadiness(PENDING).referenceText,
    },
    {
      complete: true,
      done: 3,
      referenceHeading: "Status 15 daftar pustaka",
      referenceText: "13 aman · 2 ditinjau",
      total: 3,
    },
  );
  assert.equal(
    buildReadiness({ ...PENDING, findings: [], decisions: {} }).complete,
    true,
  );
});

test("subjudul_mengikuti_status_persetujuan", () => {
  assert.match(
    approvalSubtitle(PENDING),
    /tinjau perbandingan berkas lama dan baru/,
  );
  assert.match(approvalSubtitle(SENT), /diputuskan otomatis oleh sistem/);
  assert.match(
    approvalSubtitle({ ...SENT, runStatus: "failed" }),
    /gagal melanjutkan/,
  );
});

test("persetujuan_final_hanya_dapat_dikirim_saat_menunggu_dan_terkonfirmasi", () => {
  assert.equal(isDecisionsEditable(PENDING), true);
  assert.equal(isDecisionsEditable(SENT), false);
  assert.equal(canSubmitFinalApproval(PENDING, false), false);
  assert.equal(canSubmitFinalApproval(PENDING, true), true);
  assert.equal(canSubmitFinalApproval(SENT, true), false);
});

test("tombol_setuju_terpisah_tidak_memerlukan_centang_tetapi_tetap_menunggu_keputusan_lengkap", () => {
  assert.equal(canSubmitConfirmedFinalApproval(PENDING), true);
  assert.equal(canSubmitConfirmedFinalApproval(SENT), false);
  const missing = { ...PENDING.decisions };
  delete missing["demo-approval-finding-01"];
  assert.equal(
    canSubmitConfirmedFinalApproval({ ...PENDING, decisions: missing }),
    false,
  );
});

test("pengesahan_opsional_dan_tidak_menjadi_syarat", () => {
  assert.equal(canUploadEndorsement(PENDING), true);
  assert.equal(canUploadEndorsement(SENT), false);
  assert.equal(PENDING.endorsement.uploaded, false);
  assert.equal(canSubmitFinalApproval(PENDING, true), true);
  assert.equal(buildReadiness(PENDING).outputFiles.length, 0);
  assert.deepEqual(buildReadiness(SENT).outputFiles, DEMO_OUTPUT_FILES);
});

test("pesan_sukses_persetujuan_final_mengikuti_status_run", () => {
  assert.match(finalApprovalSuccessMessage("completed"), /paket final/);
  assert.match(finalApprovalSuccessMessage("running"), /melanjutkan/);
  assert.match(finalApprovalSuccessMessage("failed"), /gagal melanjutkan/);
});

test("severityLabel_dan_severityTone_mengikuti_dua_nilai_kontrak", () => {
  assert.equal(severityLabel("penggugur"), "Wajib diperbaiki");
  assert.equal(severityTone("penggugur"), "error");
  assert.equal(severityLabel("catatan"), "Saran perbaikan");
  assert.equal(severityTone("catatan"), "warning");
});

test("aksi_bulk_hanya_untuk_run_warisan_yang_menunggu_dan_menyetujui_semua", () => {
  assert.equal(canApproveAllLegacy(PENDING), true);
  assert.equal(canApproveAllLegacy(SENT), false);
  assert.equal(
    canApproveAllLegacy({ ...PENDING, runStatus: "completed" }),
    false,
  );
  assert.deepEqual(bulkAcceptDecisions(PENDING.findings), [
    {
      decision: "accept",
      finding_id: "demo-approval-finding-01",
      note: null,
    },
    {
      decision: "accept",
      finding_id: "demo-approval-finding-02",
      note: null,
    },
    {
      decision: "accept",
      finding_id: "demo-approval-finding-03",
      note: null,
    },
  ]);
});

test("replay_keputusan_memakai_pesan_tersimpan_sebelumnya", () => {
  const replay = finalApprovalResponseNotice({
    replayed: true,
    status: "completed",
  });
  assert.equal(replay.tone, "neutral");
  assert.equal(replay.message, "Keputusan sudah tersimpan sebelumnya.");
  const fresh = finalApprovalResponseNotice({ status: "completed" });
  assert.equal(fresh.tone, "success");
  assert.match(fresh.message, /paket final/);
});


test("audit_otomatis_dikenali_dari_keputusan_dan_lewatan_tanpa_temuan", () => {
  const base = {
    actor: { full_name: "Sistem", id: "u1", role: "peneliti" as const },
    created_at: "2026-12-12T10:00:00Z",
    id: "audit-1",
    target_type: "run",
  };
  assert.equal(
    automaticDecisionFromAudit(
      [
        {
          ...base,
          action: "final_approval.decided",
          metadata: { auto: true },
          target_id: "run-1",
        },
      ],
      "run-1",
    ),
    true,
  );
  assert.equal(
    automaticDecisionFromAudit(
      [
        {
          ...base,
          action: "final_approval_skipped_no_findings",
          metadata: { run_id: "run-1" },
          target_id: "run-1",
        },
      ],
      "run-1",
    ),
    true,
  );
  assert.equal(
    automaticDecisionFromAudit(
      [
        {
          ...base,
          action: "final_approval.decided",
          metadata: { accepted: 1 },
          target_id: "run-1",
        },
      ],
      "run-1",
    ),
    false,
  );
});
