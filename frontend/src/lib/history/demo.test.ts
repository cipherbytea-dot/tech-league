import assert from "node:assert/strict";
import test from "node:test";

import { demoHistoryData } from "./demo";
import { parseCompareKey, resolveComparison } from "./versions";

test("demoHistoryData_skenario_terkirim_memuat_tiga_versi_dan_pemantauan_aktif", () => {
  const data = demoHistoryData("terkirim");
  assert.equal(data.versions.length, 3);
  assert.equal(data.latestVersion, "v3");
  assert.equal(data.versions[2]?.isFinal, true);
  assert.equal(data.monitoring.totalJobs, 15);
  assert.equal(data.monitoring.activeJobs, 15);
  assert.equal(data.retention.daysLeft, 6);
  const monitoringCard = data.summaryCards.find((card) => card.key === "monitoring");
  assert.equal(monitoringCard?.value, "15 / 15 Aktif");
  const retentionCard = data.summaryCards.find((card) => card.key === "retention");
  assert.equal(retentionCard?.value, "6 hari tersisa");
  assert.equal(
    resolveComparison(data.comparisons, "v2-v3", data.versions)?.changes.length,
    4,
  );
  assert.deepEqual(parseCompareKey("v2-v3"), { base: "v2", output: "v3" });
});

test("demoHistoryData_skenario_draf_belum_memiliki_pemantauan_maupun_final", () => {
  const data = demoHistoryData("draf");
  assert.equal(data.versions.length, 2);
  assert.equal(data.latestVersion, "v2");
  assert.equal(data.monitoring.totalJobs, 0);
  assert.equal(data.monitoring.canRunNow, false);
  assert.equal(data.finalFilename, "Draf_Proposal_v2.docx");
  assert.match(data.monitoring.notice ?? "", /setelah proyek terkirim/);
});

test("demoHistoryData_skenario_kosong_tidak_mengarang_versi_atau_audit", () => {
  const data = demoHistoryData("kosong");
  assert.equal(data.versions.length, 0);
  assert.equal(data.audit.length, 0);
  assert.equal(data.compareOptions.length, 0);
  assert.equal(data.latestVersion, "—");
  assert.equal(data.monitoring.activeJobs, 0);
  assert.match(data.auditNotice ?? "", /Belum ada aktivitas/);
});

test("demoHistoryData_audit_tanpa_isi_proposal_dan_memuat_entri_terbaru_dulu", () => {
  const data = demoHistoryData("terkirim");
  assert.equal(data.audit.length, 4);
  assert.match(data.audit[0]?.actionLabel ?? "", /Mengesahkan berkas akhir/);
  assert.match(data.audit[1]?.actionLabel ?? "", /Menyetujui 4 perubahan/);
  for (const entry of data.audit) {
    assert.equal(/Naskah|Rahasia|proposal saya/i.test(entry.actionLabel), false);
  }
});
