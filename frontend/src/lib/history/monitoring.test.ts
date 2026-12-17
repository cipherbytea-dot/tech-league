import assert from "node:assert/strict";
import test from "node:test";

import type {
  MonitoringResponse,
  Reference,
} from "@/lib/api/types";

import { demoHistoryData } from "./demo";
import {
  buildMonitoringView,
  monitoringAlertKindLabel,
  monitoringRowFromReference,
  monitoringSummaryLabel,
  runNowSuccessNotice,
  withMonitoring,
} from "./monitoring";

const REFERENCE: Reference = {
  authors: "Chen et al.",
  checked_at: "2026-12-11T20:00:00Z",
  doi: "10.1109/JSEN.2022.3184910",
  id: "ref-1",
  journal: "IEEE Sensors Journal",
  metadata_match: null,
  raw_text: "Chen et al. 2022",
  retraction_note: null,
  status: "verified",
  title: "Sensor",
  verified_via: "crossref",
  year: 2022,
};

test("monitoringRowFromReference_menyusun_baris_dari_referensi_dan_job", () => {
  const row = monitoringRowFromReference(REFERENCE, 1, {
    is_active: true,
    last_run_at: "2026-12-11T20:00:00Z",
    last_status: "verified",
    next_run_at: "2026-12-12T20:00:00Z",
    reference_id: "ref-1",
  });
  assert.equal(row.citation, "#1 Chen et al. (2022)");
  assert.equal(row.detail, "IEEE Sensors Journal");
  assert.equal(row.source, "Crossref");
  assert.equal(row.statusLabel, "Terverifikasi");
  assert.equal(row.statusTone, "success");
  assert.equal(row.lastCheckedLabel, "12 Des 2026, 03.00 WIB");
  assert.equal(row.isActive, true);
});

test("buildMonitoringView_jujur_saat_belum_terkirim_atau_endpoint_hilang", () => {
  const notSubmitted = buildMonitoringView({
    canRunNow: true,
    references: [REFERENCE],
    response: { alerts: [], jobs: [] },
    submitted: false,
    unavailable: false,
  });
  assert.match(notSubmitted.notice ?? "", /setelah proyek terkirim/);
  assert.equal(notSubmitted.canRunNow, false);
  assert.equal(monitoringSummaryLabel(notSubmitted), "0 / 0 Aktif");

  const unavailable = buildMonitoringView({
    canRunNow: true,
    references: [],
    response: null,
    submitted: true,
    unavailable: true,
  });
  assert.equal(unavailable.available, false);
  assert.equal(unavailable.canRunNow, false);
  assert.equal(monitoringSummaryLabel(unavailable), "Belum tersedia");
});

test("buildMonitoringView_menggabungkan_job_alert_dan_izin_aksi", () => {
  const response: MonitoringResponse = {
    alerts: [
      {
        acknowledged_at: null,
        created_at: "2026-12-11T20:00:00Z",
        id: "alert-1",
        kind: "retraction",
        message: "Artikel ditarik.",
        reference_id: "ref-1",
      },
    ],
    jobs: [
      {
        is_active: true,
        last_run_at: "2026-12-11T20:00:00Z",
        last_status: "verified",
        next_run_at: "2026-12-12T20:00:00Z",
        reference_id: "ref-1",
      },
      {
        is_active: false,
        last_run_at: null,
        last_status: null,
        next_run_at: "2026-12-12T20:00:00Z",
        reference_id: "ref-hilang",
      },
    ],
  };
  const view = buildMonitoringView({
    canRunNow: true,
    references: [REFERENCE],
    response,
    submitted: true,
    unavailable: false,
  });
  assert.equal(view.totalJobs, 2);
  assert.equal(view.activeJobs, 1);
  assert.equal(view.rows.length, 1);
  assert.equal(view.canRunNow, true);
  assert.equal(view.canAcknowledge, true);
  assert.equal(view.alerts[0]?.kindLabel, "Artikel ditarik penerbit");
  assert.equal(monitoringSummaryLabel(view), "1 / 2 Aktif");
});

test("monitoringAlertKindLabel_dan_runNowSuccessNotice_memakai_bahasa_indikatif", () => {
  assert.equal(monitoringAlertKindLabel("baru"), "Peringatan pemantauan");
  assert.equal(
    runNowSuccessNotice({
      alerts_created: 0,
      checked: 15,
      project_id: "p",
      status: "submitted",
    }),
    "Cek ulang selesai: 15 rujukan diperiksa. Tidak ada peringatan baru.",
  );
  assert.match(
    runNowSuccessNotice({
      alerts_created: 2,
      checked: 14,
      project_id: "p",
      status: "submitted",
    }),
    /2 peringatan baru tercatat/,
  );
});

test("withMonitoring_memperbarui_kartu_ringkas_pemantauan", () => {
  const data = demoHistoryData("terkirim");
  const updated = withMonitoring(data, {
    ...data.monitoring,
    activeJobs: 0,
    totalJobs: 0,
  });
  const card = updated.summaryCards.find((item) => item.key === "monitoring");
  assert.equal(card?.value, "0 / 0 Aktif");
  assert.equal(card?.tone, "neutral");
});
