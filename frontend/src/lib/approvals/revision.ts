import type {
  CitationStyle,
  MarginSide,
  RevisionActionPayload,
  RevisionPreview,
} from "@/lib/api/types";

export const MIN_MARGIN_CM = 0;
export const MAX_MARGIN_CM = 10;
export const MIN_FONT_SIZE_PT = 6;
export const MAX_FONT_SIZE_PT = 24;
export const MIN_LINE_SPACING = 1;
export const MAX_LINE_SPACING = 3;
export const MARGIN_SIDES: readonly MarginSide[] = [
  "top",
  "right",
  "bottom",
  "left",
];
export const CITATION_STYLES: readonly ("apa" | "ieee")[] = ["apa", "ieee"];

const ACTION_LABELS: Record<RevisionActionPayload["action"], string> = {
  set_margin: "Atur margin",
  set_font_family: "Ganti jenis huruf",
  set_font_size: "Ganti ukuran huruf",
  set_line_spacing: "Atur spasi baris",
  normalize_citation_style: "Seragamkan gaya sitasi",
};

const ELEMENT_LABELS: Record<string, string> = {
  margin_kiri: "Margin kiri",
  margin_kanan: "Margin kanan",
  margin_atas: "Margin atas",
  margin_bawah: "Margin bawah",
  jenis_huruf: "Jenis huruf",
  ukuran_huruf: "Ukuran huruf",
  spasi_baris: "Spasi baris",
  gaya_sitasi: "Gaya sitasi",
};

const MARGIN_ELEMENTS: Record<string, MarginSide> = {
  margin_kiri: "left",
  margin_kanan: "right",
  margin_atas: "top",
  margin_bawah: "bottom",
};

export const REVISION_ACTION_OPTIONS: {
  value: RevisionActionPayload["action"];
  label: string;
}[] = (
  Object.keys(ACTION_LABELS) as RevisionActionPayload["action"][]
).map((value) => ({ label: ACTION_LABELS[value], value }));

export function revisionActionLabel(action: RevisionActionPayload): string {
  return ACTION_LABELS[action.action];
}

export function previewElementLabel(element: string): string {
  return ELEMENT_LABELS[element] ?? element.replaceAll("_", " ");
}

function numberFromText(value: string | null): number | null {
  if (!value) {
    return null;
  }
  const match = value.replace(",", ".").match(/-?\d+(?:\.\d+)?/);
  if (!match) {
    return null;
  }
  const parsed = Number(match[0]);
  return Number.isFinite(parsed) ? parsed : null;
}

function formatDecimal(value: number, digits: number): string {
  return value.toFixed(digits).replace(".", ",");
}

/** Membentuk teks "setelah" yang sama dengan pratinjau backend. */
export function formatRevisionActionAfter(action: RevisionActionPayload): string {
  switch (action.action) {
    case "set_margin":
      return `${formatDecimal(action.params.cm, 2)} cm`;
    case "set_font_family":
      return action.params.family;
    case "set_font_size":
      return `${action.params.pt} pt`;
    case "set_line_spacing":
      return formatDecimal(action.params.value, 1);
    case "normalize_citation_style":
      return action.params.style.toUpperCase();
  }
}

/** Validasi dan normalisasi payload sunting sesuai batas kontrak §6.11. */
export function normalizeRevisionAction(
  payload: unknown,
): RevisionActionPayload | null {
  if (typeof payload !== "object" || payload === null) {
    return null;
  }
  const record = payload as { action?: unknown; params?: unknown };
  if (typeof record.action !== "string") {
    return null;
  }
  if (typeof record.params !== "object" || record.params === null) {
    return null;
  }
  const params = record.params as Record<string, unknown>;
  switch (record.action) {
    case "set_margin": {
      const side = params.side;
      const cm = params.cm;
      if (
        typeof side !== "string" ||
        !(MARGIN_SIDES as readonly string[]).includes(side) ||
        typeof cm !== "number" ||
        !Number.isFinite(cm) ||
        cm < MIN_MARGIN_CM ||
        cm > MAX_MARGIN_CM
      ) {
        return null;
      }
      return { action: "set_margin", params: { cm, side: side as MarginSide } };
    }
    case "set_font_family": {
      const family = params.family;
      if (typeof family !== "string" || !family.trim()) {
        return null;
      }
      return { action: "set_font_family", params: { family: family.trim() } };
    }
    case "set_font_size": {
      const pt = params.pt;
      if (
        typeof pt !== "number" ||
        !Number.isFinite(pt) ||
        pt < MIN_FONT_SIZE_PT ||
        pt > MAX_FONT_SIZE_PT
      ) {
        return null;
      }
      return { action: "set_font_size", params: { pt } };
    }
    case "set_line_spacing": {
      const value = params.value;
      if (
        typeof value !== "number" ||
        !Number.isFinite(value) ||
        value < MIN_LINE_SPACING ||
        value > MAX_LINE_SPACING
      ) {
        return null;
      }
      return { action: "set_line_spacing", params: { value } };
    }
    case "normalize_citation_style": {
      const style = params.style;
      if (style !== "apa" && style !== "ieee") {
        return null;
      }
      return { action: "normalize_citation_style", params: { style } };
    }
    default:
      return null;
  }
}

/**
 * Menyimpulkan aksi sunting dari pratinjau backend. Dipakai di mode live
 * karena daftar persetujuan hanya mengirim nama unsur dan nilai setelahnya.
 */
export function inferRevisionAction(
  element: string,
  after: string | null,
): RevisionActionPayload | null {
  if (!after) {
    return null;
  }
  const side = MARGIN_ELEMENTS[element];
  if (side) {
    const cm = numberFromText(after);
    return normalizeRevisionAction({ action: "set_margin", params: { cm, side } });
  }
  if (element === "jenis_huruf") {
    return normalizeRevisionAction({
      action: "set_font_family",
      params: { family: after },
    });
  }
  if (element === "ukuran_huruf") {
    return normalizeRevisionAction({
      action: "set_font_size",
      params: { pt: numberFromText(after) },
    });
  }
  if (element === "spasi_baris") {
    return normalizeRevisionAction({
      action: "set_line_spacing",
      params: { value: numberFromText(after) },
    });
  }
  if (element === "gaya_sitasi") {
    const style = after.trim().toLowerCase();
    if (style !== "apa" && style !== "ieee") {
      return null;
    }
    return { action: "normalize_citation_style", params: { style } };
  }
  return null;
}

export function liveEditableProposal(
  preview: RevisionPreview | undefined,
): RevisionActionPayload | null {
  if (!preview) {
    return null;
  }
  return inferRevisionAction(preview.element, preview.after);
}

export interface RevisionFormState {
  action: RevisionActionPayload["action"];
  side: MarginSide;
  cm: string;
  family: string;
  pt: string;
  value: string;
  style: "apa" | "ieee";
}

export function revisionFormFromAction(
  action: RevisionActionPayload,
): RevisionFormState {
  const base: RevisionFormState = {
    action: action.action,
    cm: "3",
    family: "Times New Roman",
    pt: "12",
    side: "left",
    style: "apa",
    value: "1.5",
  };
  switch (action.action) {
    case "set_margin":
      return {
        ...base,
        cm: String(action.params.cm),
        side: action.params.side,
      };
    case "set_font_family":
      return { ...base, family: action.params.family };
    case "set_font_size":
      return { ...base, pt: String(action.params.pt) };
    case "set_line_spacing":
      return { ...base, value: String(action.params.value) };
    case "normalize_citation_style":
      return { ...base, style: action.params.style };
  }
}

export type RevisionFormResult =
  | { ok: true; action: RevisionActionPayload }
  | { ok: false; error: string };

function parseNumberInput(raw: string): number | null {
  const normalized = raw.trim().replace(",", ".");
  if (!normalized) {
    return null;
  }
  const value = Number(normalized);
  return Number.isFinite(value) ? value : null;
}

export function revisionActionFromForm(
  form: RevisionFormState,
): RevisionFormResult {
  switch (form.action) {
    case "set_margin": {
      const cm = parseNumberInput(form.cm);
      if (cm === null) {
        return { ok: false, error: "Batas margin wajib berupa angka." };
      }
      const action = normalizeRevisionAction({
        action: "set_margin",
        params: { cm, side: form.side },
      });
      return action
        ? { action, ok: true }
        : { ok: false, error: "Batas margin 0-10 cm." };
    }
    case "set_font_family": {
      const action = normalizeRevisionAction({
        action: "set_font_family",
        params: { family: form.family },
      });
      return action
        ? { action, ok: true }
        : { ok: false, error: "Nama jenis huruf wajib diisi." };
    }
    case "set_font_size": {
      const pt = parseNumberInput(form.pt);
      if (pt === null) {
        return { ok: false, error: "Ukuran huruf wajib berupa angka." };
      }
      const action = normalizeRevisionAction({
        action: "set_font_size",
        params: { pt },
      });
      return action
        ? { action, ok: true }
        : { ok: false, error: "Ukuran huruf 6-24 pt." };
    }
    case "set_line_spacing": {
      const value = parseNumberInput(form.value);
      if (value === null) {
        return { ok: false, error: "Spasi baris wajib berupa angka." };
      }
      const action = normalizeRevisionAction({
        action: "set_line_spacing",
        params: { value },
      });
      return action
        ? { action, ok: true }
        : { ok: false, error: "Spasi baris 1,0-3,0." };
    }
    case "normalize_citation_style": {
      const style: CitationStyle = form.style;
      return { action: { action: "normalize_citation_style", params: { style: style === "ieee" ? "ieee" : "apa" } }, ok: true };
    }
  }
}
