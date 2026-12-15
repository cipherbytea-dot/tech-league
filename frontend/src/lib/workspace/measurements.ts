import type { RunEvent } from "@/lib/api/types";

import { formatMeasuredNumber } from "./format";
import type { MeasurementCard, MeasurementSummary } from "./model";

type UnknownRecord = Record<string, unknown>;

function isRecord(value: unknown): value is UnknownRecord {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function numberOf(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function textOf(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function extractMeasurementPayload(event: RunEvent): UnknownRecord | null {
  if (event.type !== "tool_result" || event.tool_name !== "measure_format") {
    return null;
  }
  const payload = event.payload;
  const candidates = [payload.data, payload.result, payload];
  for (const candidate of candidates) {
    if (!isRecord(candidate)) {
      continue;
    }
    const format = textOf(candidate.format);
    if (format && (Array.isArray(candidate.sections) || isRecord(candidate.typography))) {
      return candidate;
    }
  }
  return null;
}

function latestMeasurement(events: RunEvent[]): UnknownRecord | null {
  let found: UnknownRecord | null = null;
  for (const event of events) {
    const payload = extractMeasurementPayload(event);
    if (payload) {
      found = payload;
    }
  }
  return found;
}

function formatLabel(format: string): string {
  if (format.toLowerCase() === "docx") {
    return "Word";
  }
  if (format.toLowerCase() === "pdf") {
    return "PDF";
  }
  return format.toUpperCase();
}

function confidenceLabel(value: unknown): string {
  const confidence = textOf(value);
  if (confidence === "pasti") {
    return "Pasti";
  }
  if (confidence === "perkiraan") {
    return "Perkiraan";
  }
  return "Belum diketahui";
}

function marginValue(sections: unknown): string | null {
  if (!Array.isArray(sections) || sections.length === 0) {
    return null;
  }
  const first = sections[0];
  if (!isRecord(first) || !isRecord(first.margins_cm)) {
    return null;
  }
  const margins = first.margins_cm;
  const order = ["top", "right", "bottom", "left"];
  const values = order.map((side) => numberOf(margins[side]));
  if (values.some((value) => value === null)) {
    return null;
  }
  const numbers = values as number[];
  const allEqual = numbers.every((value) => value === numbers[0]);
  if (allEqual) {
    return `${formatMeasuredNumber(numbers[0] ?? 0)} cm`;
  }
  return `${numbers.map(formatMeasuredNumber).join("-")} cm`;
}

function typographyValue(
  typography: unknown,
  sections: unknown,
): string | null {
  let font: string | null = null;
  let size: number | null = null;
  if (isRecord(typography)) {
    font = textOf(typography.default_font);
    size = numberOf(typography.default_size_pt);
  }
  if ((!font || size === null) && Array.isArray(sections) && sections.length > 0) {
    const first = sections[0];
    if (isRecord(first) && isRecord(first.typography)) {
      font = font ?? textOf(first.typography.font_name);
      size = size ?? numberOf(first.typography.font_size_pt);
    }
  }
  const parts = [font, size === null ? null : `${formatMeasuredNumber(size)}pt`];
  const present = parts.filter((part): part is string => Boolean(part));
  return present.length > 0 ? present.join(" ") : null;
}

function spacingValue(spacing: unknown): { value: string | null; hasAll: boolean } {
  if (!Array.isArray(spacing) || spacing.length === 0) {
    return { value: null, hasAll: false };
  }
  const values = spacing.map((entry) =>
    isRecord(entry) ? numberOf(entry.line_spacing) : null,
  );
  if (values.some((value) => value === null)) {
    return { value: null, hasAll: false };
  }
  const unique = Array.from(
    new Set((values as number[]).map(formatMeasuredNumber)),
  );
  return { value: unique.join("-"), hasAll: true };
}

function card(
  key: string,
  label: string,
  value: string | null,
  detail: string | null,
  tone: MeasurementCard["tone"],
): MeasurementCard {
  const resolvedTone =
    value === null ? (tone === "warning" ? "warning" : "neutral") : tone;
  return {
    key,
    label,
    value: value ?? "Tidak tersedia",
    detail,
    tone: resolvedTone,
  };
}

function buildCards(data: UnknownRecord): MeasurementCard[] {
  const margin = marginValue(data.sections);
  const type = typographyValue(data.typography, data.sections);
  const spacing = spacingValue(data.spacing);
  const pageCount = numberOf(data.page_count);
  const pageNumbers = isRecord(data.page_numbers)
    ? data.page_numbers.present === true
    : null;
  const pageDetail =
    pageNumbers === null
      ? null
      : pageNumbers
        ? "Nomor halaman terdeteksi"
        : "Nomor halaman tidak terdeteksi";
  return [
    card("margin", "Margin", margin, margin ? "Terukur" : null, "success"),
    card("font", "Huruf", type, type ? "Terukur" : null, "success"),
    card(
      "spacing",
      "Spasi",
      spacing.value,
      spacing.value ? "Terukur" : "Sebagian tidak terbaca",
      spacing.hasAll ? "success" : "warning",
    ),
    card(
      "pages",
      "Halaman",
      pageCount === null ? null : `${formatMeasuredNumber(pageCount)} halaman`,
      pageDetail,
      pageNumbers === false ? "warning" : "success",
    ),
  ];
}

/** Ringkasan ukuran dari hasil `measure_format` terakhir dalam event run. */
export function measurementSummaryFromEvents(
  events: RunEvent[],
): MeasurementSummary {
  const data = latestMeasurement(events);
  if (!data) {
    return {
      title: "Ringkasan Ukuran Berkas",
      pagesLabel: null,
      available: false,
      cards: [],
      note: "Ringkasan ukuran belum tersedia pada data pemeriksaan ini.",
    };
  }
  const pageCount = numberOf(data.page_count);
  return {
    title: `Ringkasan Ukuran Berkas (${formatLabel(
      textOf(data.format) ?? "dokumen",
    )} · ${confidenceLabel(data.overall_confidence)})`,
    pagesLabel:
      pageCount === null
        ? null
        : `${formatMeasuredNumber(pageCount)} halaman`,
    available: true,
    cards: buildCards(data),
    note: null,
  };
}
