import type { HistoryScenario, HistoryView } from "./model";

export interface HistoryQuery {
  skenario?: string | string[];
  bandingkan?: string | string[];
  lampiran?: string | string[];
  hapus?: string | string[];
  tampilan?: string | string[];
  modal?: string | string[];
}

export interface HistoryParams {
  scenario: HistoryScenario;
  view: HistoryView;
  compareKey: string | null;
  deleteModal: boolean;
}

const SCENARIOS: readonly HistoryScenario[] = ["terkirim", "draf", "kosong"];
const COMPARE_KEY_PATTERN = /^v([1-9][0-9]*)-v([1-9][0-9]*)$/;

function firstValue(value: string | string[] | undefined): string | null {
  if (Array.isArray(value)) {
    return value[0] ?? null;
  }
  return value ?? null;
}

function isTruthy(value: string | null): boolean {
  return value === "1" || value === "true" || value === "ya";
}

/** Membaca query demo: skenario, tampilan, pasangan versi, dan modal hapus. */
export function parseHistoryParams(query: HistoryQuery): HistoryParams {
  const rawScenario = firstValue(query.skenario);
  const scenario =
    rawScenario && (SCENARIOS as readonly string[]).includes(rawScenario)
      ? (rawScenario as HistoryScenario)
      : "terkirim";

  const rawView = firstValue(query.tampilan);
  const rawCompare = firstValue(query.bandingkan)?.trim() ?? "";
  const compareMatch = rawCompare.match(COMPARE_KEY_PATTERN);
  const compareValid = Boolean(
    compareMatch &&
      Number(compareMatch[1]) < Number(compareMatch[2]),
  );
  const compareKey = compareValid ? rawCompare : null;

  let view: HistoryView = "utama";
  if (isTruthy(firstValue(query.lampiran)) || rawView === "lampiran") {
    view = "lampiran";
  } else if (rawCompare !== "" || rawView === "bandingkan") {
    view = "bandingkan";
  }

  const deleteModal =
    isTruthy(firstValue(query.hapus)) || firstValue(query.modal) === "hapus";

  return { compareKey, deleteModal, scenario, view };
}
