import assert from "node:assert/strict";
import test from "node:test";

import type { AuditEntry } from "@/lib/api/types";

import {
  auditActorLabel,
  auditEntryView,
  sanitizeAuditAction,
} from "./audit";

test("sanitizeAuditAction_menerjemahkan_aksi_kanonik_tanpa_isi_bebas", () => {
  assert.equal(
    sanitizeAuditAction("gate2.authorized", {
      from_version: "v2",
      to_version: "v3",
    }),
    "Mengesahkan berkas akhir v2 → v3 dan mencatat ke Riwayat",
  );
  assert.equal(
    sanitizeAuditAction("gate1.decided", { approved: 4 }),
    "Memutuskan 4 temuan pada Gerbang 1",
  );
  assert.equal(
    sanitizeAuditAction("document.uploaded", {
      consent: true,
      format: "docx",
      kind: "draft",
      version_label: "v2",
    }),
    "Mengunggah draf v2 (.docx) dengan persetujuan pemrosesan data",
  );
  assert.equal(
    sanitizeAuditAction("run.completed", { checked: 15 }),
    "Menyelesaikan cek 15 pustaka (Crossref → OpenAlex → DOAJ)",
  );
  assert.equal(
    sanitizeAuditAction("project.created", null),
    "Membuat proyek",
  );
});

test("sanitizeAuditAction_tidak_membocorkan_teks_metadata_bebas", () => {
  const secret = "Naskah rahasia milik pengusul";
  const result = sanitizeAuditAction("project.updated", {
    note: secret,
    title: secret,
  });
  assert.equal(result, "Memperbarui data proyek");
  assert.equal(result.includes(secret), false);
  assert.equal(sanitizeAuditAction("aksi.tak.dikenal", { x: secret }), "Aktivitas sistem tercatat");
});

test("sanitizeAuditAction_mengabaikan_nilai_metadata_yang_tidak_valid", () => {
  assert.equal(
    sanitizeAuditAction("gate2.authorized", { from_version: "rahasia" }),
    "Mengesahkan berkas akhir dan mencatat ke Riwayat",
  );
  assert.equal(
    sanitizeAuditAction("gate1.decided", { approved: -1 }),
    "Menyimpan keputusan Gerbang 1",
  );
  assert.equal(
    sanitizeAuditAction("document.uploaded", { kind: "lain", format: "exe" }),
    "Mengunggah dokumen",
  );
});

test("auditActorLabel_dan_auditEntryView_menampilkan_pelaku_dan_waktu_wib", () => {
  assert.equal(auditActorLabel(null), "Agen Telisik");
  assert.equal(
    auditActorLabel({ full_name: "Dr. Rina", id: "u1", role: "pengusul" }),
    "Pengusul · Dr. Rina",
  );
  const entry: AuditEntry = {
    action: "monitoring.alert_acknowledged",
    actor: { full_name: "  ", id: "u2", role: "peninjau" },
    created_at: "2026-12-11T19:45:00Z",
    id: "audit-1",
    metadata: null,
    target_id: "run-1",
    target_type: "run",
  };
  const view = auditEntryView(entry);
  assert.equal(view.actorLabel, "Peninjau · Tanpa nama");
  assert.equal(view.actionLabel, "Mengakui peringatan pemantauan pustaka");
  assert.equal(view.timeLabel, "12 Des 2026, 02.45 WIB");
  assert.equal(view.id, "audit-1");
});
