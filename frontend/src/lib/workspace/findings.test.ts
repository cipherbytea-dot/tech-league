import assert from "node:assert/strict";
import test from "node:test";

import type { Finding } from "@/lib/api/types";

import { DEMO_FINDINGS } from "./demo";
import {
  findingDetailBadge,
  findingListBadge,
  findingListSubtitle,
  findingMetaLabel,
  fromApprovalFinding,
  fromFinding,
  groupFindings,
  makeFindingView,
  summarizeFindings,
} from "./findings";

test("groupFindings_memisahkan_penggugur_dan_catatan", () => {
  const groups = groupFindings(DEMO_FINDINGS);
  assert.equal(groups.penggugur.length, 3);
  assert.equal(groups.catatan.length, 5);
});

test("summarizeFindings_menghitung_tiga_penggugur_lima_catatan", () => {
  assert.deepEqual(summarizeFindings(DEMO_FINDINGS), {
    catatan: 5,
    penggugur: 3,
  });
});

test("findingListBadge_memberi_label_sesuai_sifat_temuan", () => {
  const anggaran = DEMO_FINDINGS[0];
  const ditarik = DEMO_FINDINGS[1];
  const spasi = DEMO_FINDINGS[3];
  const sitasi = DEMO_FINDINGS[4];
  assert.ok(anggaran && ditarik && spasi && sitasi);
  assert.deepEqual(findingListBadge(anggaran), {
    label: "Wajib",
    tone: "error",
  });
  assert.deepEqual(findingListBadge(ditarik), {
    label: "Bermasalah",
    tone: "error",
  });
  assert.deepEqual(findingListBadge(spasi), {
    label: "Bisa diperbaiki",
    tone: "primary",
  });
  assert.deepEqual(findingListBadge(sitasi), {
    label: "Saran",
    tone: "neutral",
  });
});

test("findingDetailBadge_memakai_bahasa_indikasi", () => {
  const penggugur = DEMO_FINDINGS[0];
  const catatan = DEMO_FINDINGS[3];
  assert.ok(penggugur && catatan);
  assert.deepEqual(findingDetailBadge(penggugur), {
    label: "Wajib Diperbaiki",
    tone: "error",
  });
  assert.deepEqual(findingDetailBadge(catatan), {
    label: "Saran Perbaikan",
    tone: "warning",
  });
});

test("findingMetaLabel_menyertakan_keyakinan_dan_kategori", () => {
  const anggaran = DEMO_FINDINGS[0];
  assert.ok(anggaran);
  assert.equal(findingMetaLabel(anggaran), "Pemeriksaan pasti · Hitungan angka");
});

test("findingMetaLabel_tidak_mengarang_rincian_tanpa_keyakinan", () => {
  const view = fromApprovalFinding({
    finding_id: "f-1",
    severity: "penggugur",
    suggested_action: "Perbaiki margin.",
    title: "Margin kiri kurang",
  });
  assert.equal(findingMetaLabel(view), "Ringkasan Persetujuan Final");
});

test("findingListSubtitle_jatuh_ke_ringkasan_saat_bukti_belum_ada", () => {
  const view = fromApprovalFinding({
    finding_id: "f-1",
    severity: "catatan",
    suggested_action: "Rapikan spasi.",
    title: "Spasi baris",
  });
  assert.equal(
    findingListSubtitle(view),
    "Ringkasan persetujuan · rincian bukti belum tersedia",
  );
});

test("fromFinding_memetakan_halaman_bukti_dan_proposal", () => {
  const finding: Finding = {
    code: "MARGIN_KIRI_MIN",
    confidence: "pasti",
    description: "Margin kiri minimal 3 cm.",
    evidence: {
      draft_locator: { char: 0, paragraph: 2, section: 0 },
      draft_page: 12,
      excerpt: "Margin 2,54 cm",
      guide_page: 8,
    },
    id: "f-1",
    proposal: { action: "set_margin", params: { cm: 3, side: "left" } },
    severity: "penggugur",
    status: "open",
    title: "Margin kiri kurang",
    ai_note: "Margin yang konsisten memudahkan penilaian format.",
  };
  const view = fromFinding(finding);
  assert.equal(view.source, "findings");
  assert.equal(view.guidePage, 8);
  assert.equal(view.draftPage, 12);
  assert.equal(view.excerpt, "Margin 2,54 cm");
  assert.equal(view.proposalAction, "set_margin");
  assert.equal(view.confidence, "pasti");
  assert.equal(view.aiNote, "Margin yang konsisten memudahkan penilaian format.");
});

test("makeFindingView_mengisi_nilai_bawaan_yang_aman", () => {
  const view = makeFindingView({
    code: null,
    confidence: null,
    description: null,
    detailNote: null,
    draftNote: null,
    draftPage: null,
    draftQuote: null,
    excerpt: null,
    guidePage: null,
    id: "f-2",
    listSubtitle: null,
    proposalAction: null,
    revisionNotePrefill: null,
    ruleNote: null,
    ruleQuote: null,
    severity: "catatan",
    status: null,
    title: "Temuan contoh",
  });
  assert.equal(view.source, "findings");
  assert.equal(view.suggestedAction, null);
  assert.equal(view.aiNote, null);
});
