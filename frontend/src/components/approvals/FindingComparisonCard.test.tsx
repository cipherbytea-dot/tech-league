import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import type { ApprovalFindingView } from "@/lib/approvals/model";

import { FindingComparisonCard } from "./FindingComparisonCard";

const FINDING: ApprovalFindingView = {
  confidence: "pasti",
  editableProposal: null,
  evidence: {
    draftLocator: { char: 0, paragraph: 7, section: 0 },
    draftPage: null,
    excerpt: "Margin kiri 2,54 cm.",
    guidePage: 12,
  },
  id: "finding-1",
  metadata: "Pratinjau Margin kiri · Perbaiki margin kiri.",
  newLabel: "Baru (v3 · Pratinjau revisi)",
  newText: "3,00 cm",
  oldLabel: "Lama (v2 · Draf)",
  oldText: "2,54 cm",
  severity: "penggugur",
  suggestedAction: "Perbaiki margin kiri.",
  title: "Margin kiri kurang",
};

const DECISION = {
  decision: "accept" as const,
  editedAction: null,
  note: "",
};

function plainText(html: string): string {
  return html
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function renderCard(finding: ApprovalFindingView): string {
  const html = renderToStaticMarkup(
    <FindingComparisonCard
      editable
      finding={finding}
      onOpenDialog={() => {}}
      state={DECISION}
    />,
  );
  return plainText(html);
}

test("kartu_perbandingan_menampilkan_severity_lokasi_draf_dan_keyakinan", () => {
  const text = renderCard(FINDING);

  assert.ok(text.includes("Margin kiri kurang"));
  assert.ok(text.includes("Wajib diperbaiki"));
  assert.ok(text.includes("Keyakinan pasti"));
  assert.ok(text.includes("Panduan hal. 12 · Draf: bagian 1, paragraf 8"));
  assert.ok(text.includes("Margin kiri 2,54 cm."));
  assert.ok(text.includes("Disetujui"));
  const html = renderToStaticMarkup(
    <FindingComparisonCard
      editable
      finding={FINDING}
      onOpenDialog={() => {}}
      state={DECISION}
    />,
  );
  assert.equal(html.includes('type="checkbox"'), false);
});

test("kartu_perbandingan_menyatakan_bukti_dan_keyakinan_belum_tersedia", () => {
  const text = renderCard({
    ...FINDING,
    confidence: null,
    evidence: null,
    severity: "catatan",
  });

  assert.ok(text.includes("Saran perbaikan"));
  assert.ok(text.includes("Rincian bukti dan keyakinan belum tersedia dari server."));
  assert.equal(text.includes("Keyakinan pasti"), false);
});

test("kartu_perbandingan_menandai_keyakinan_belum_tersedia_bila_bukti_ada", () => {
  const text = renderCard({ ...FINDING, confidence: null });

  assert.ok(text.includes("Keyakinan belum tersedia"));
  assert.ok(text.includes("Panduan hal. 12 · Draf: bagian 1, paragraf 8"));
  assert.ok(text.includes("Margin kiri 2,54 cm."));
});
