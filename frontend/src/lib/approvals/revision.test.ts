import assert from "node:assert/strict";
import test from "node:test";

import {
  formatRevisionActionAfter,
  inferRevisionAction,
  normalizeRevisionAction,
  previewElementLabel,
  revisionActionFromForm,
  revisionActionLabel,
  revisionFormFromAction,
} from "./revision";

test("normalizeRevisionAction_menerima_dan_menormalkan_lima_aksi_6_11", () => {
  assert.deepEqual(
    normalizeRevisionAction({ action: "set_margin", params: { side: "left", cm: 3 } }),
    { action: "set_margin", params: { side: "left", cm: 3 } },
  );
  assert.deepEqual(
    normalizeRevisionAction({
      action: "set_font_family",
      params: { family: "  Times New Roman  " },
    }),
    { action: "set_font_family", params: { family: "Times New Roman" } },
  );
  assert.deepEqual(
    normalizeRevisionAction({ action: "set_font_size", params: { pt: 12 } }),
    { action: "set_font_size", params: { pt: 12 } },
  );
  assert.deepEqual(
    normalizeRevisionAction({ action: "set_line_spacing", params: { value: 1.5 } }),
    { action: "set_line_spacing", params: { value: 1.5 } },
  );
  assert.deepEqual(
    normalizeRevisionAction({
      action: "normalize_citation_style",
      params: { style: "apa" },
    }),
    { action: "normalize_citation_style", params: { style: "apa" } },
  );
});

test("normalizeRevisionAction_menolak_batas_dan_medan_tidak_dikenal", () => {
  assert.equal(
    normalizeRevisionAction({ action: "set_margin", params: { side: "kiri", cm: 3 } }),
    null,
  );
  assert.equal(
    normalizeRevisionAction({ action: "set_margin", params: { side: "left", cm: 10.1 } }),
    null,
  );
  assert.equal(
    normalizeRevisionAction({ action: "set_font_size", params: { pt: 5.9 } }),
    null,
  );
  assert.equal(
    normalizeRevisionAction({ action: "set_font_size", params: { pt: 24.1 } }),
    null,
  );
  assert.equal(
    normalizeRevisionAction({ action: "set_line_spacing", params: { value: 3.1 } }),
    null,
  );
  assert.equal(
    normalizeRevisionAction({ action: "rewrite_text", params: {} }),
    null,
  );
  assert.equal(normalizeRevisionAction(null), null);
  assert.equal(
    normalizeRevisionAction({ action: "set_font_family", params: { family: "   " } }),
    null,
  );
});

test("formatRevisionActionAfter_memakai_format_pratinjau_backend", () => {
  assert.equal(
    formatRevisionActionAfter({ action: "set_margin", params: { side: "left", cm: 3 } }),
    "3,00 cm",
  );
  assert.equal(
    formatRevisionActionAfter({ action: "set_line_spacing", params: { value: 1.5 } }),
    "1,5",
  );
  assert.equal(
    formatRevisionActionAfter({ action: "set_font_size", params: { pt: 12 } }),
    "12 pt",
  );
  assert.equal(
    formatRevisionActionAfter({
      action: "normalize_citation_style",
      params: { style: "ieee" },
    }),
    "IEEE",
  );
});

test("inferRevisionAction_menyimpulkan_aksi_dari_pratinjau_live", () => {
  assert.deepEqual(inferRevisionAction("margin_kiri", "3,00 cm"), {
    action: "set_margin",
    params: { cm: 3, side: "left" },
  });
  assert.deepEqual(inferRevisionAction("spasi_baris", "1.50"), {
    action: "set_line_spacing",
    params: { value: 1.5 },
  });
  assert.deepEqual(inferRevisionAction("gaya_sitasi", "APA"), {
    action: "normalize_citation_style",
    params: { style: "apa" },
  });
  assert.equal(inferRevisionAction("unsur_lain", "1,5"), null);
  assert.equal(inferRevisionAction("margin_kiri", null), null);
  assert.equal(inferRevisionAction("margin_kiri", "99 cm"), null);
});

test("revisionFormFromAction_dan_revisionActionFromForm_bolak_balik", () => {
  const action = { action: "set_margin" as const, params: { side: "top" as const, cm: 3 } };
  const result = revisionActionFromForm(revisionFormFromAction(action));
  assert.deepEqual(result, { action, ok: true });
  const spacing = revisionActionFromForm({
    action: "set_line_spacing",
    cm: "3",
    family: "Times New Roman",
    pt: "12",
    side: "left",
    style: "apa",
    value: "1,75",
  });
  assert.deepEqual(spacing, {
    action: { action: "set_line_spacing", params: { value: 1.75 } },
    ok: true,
  });
});

test("revisionActionFromForm_menolak_isian_tidak_valid", () => {
  const base = {
    action: "set_margin" as const,
    cm: "bukan angka",
    family: "Times New Roman",
    pt: "12",
    side: "left" as const,
    style: "apa" as const,
    value: "1.5",
  };
  assert.deepEqual(revisionActionFromForm(base), {
    error: "Batas margin wajib berupa angka.",
    ok: false,
  });
  assert.equal(
    revisionActionFromForm({ ...base, cm: "11" }).ok,
    false,
  );
  assert.equal(
    revisionActionFromForm({ ...base, action: "set_font_size", cm: "3", pt: "30" }).ok,
    false,
  );
  assert.equal(
    revisionActionFromForm({ ...base, action: "set_line_spacing", cm: "3", value: "0.5" }).ok,
    false,
  );
});

test("label_aksi_dan_unsur_memakai_bahasa_indonesia", () => {
  assert.equal(
    revisionActionLabel({ action: "set_line_spacing", params: { value: 1.5 } }),
    "Atur spasi baris",
  );
  assert.equal(previewElementLabel("margin_kiri"), "Margin kiri");
  assert.equal(previewElementLabel("spasi_baris"), "Spasi baris");
  assert.equal(previewElementLabel("tidak_dikenal"), "tidak dikenal");
});
