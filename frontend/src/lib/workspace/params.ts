import type { WorkspaceScenario, WorkspaceTab } from "./model";

export interface WorkspaceQuery {
  tab?: string | string[];
  skenario?: string | string[];
  demo?: string | string[];
}

export interface WorkspaceParams {
  tab: WorkspaceTab;
  scenario: WorkspaceScenario;
}

function firstValue(value: string | string[] | undefined): string | null {
  if (Array.isArray(value)) {
    return value[0] ?? null;
  }
  return value ?? null;
}

/** Tab awal Ruang Kerja; nilai tak dikenal kembali ke Temuan. */
export function parseWorkspaceTab(value: string | string[] | undefined): WorkspaceTab {
  return firstValue(value) === "pustaka" ? "pustaka" : "temuan";
}

/** Skenario demo layanan pustaka; hanya `offline` yang dikenali. */
export function parseWorkspaceScenario(
  value: string | string[] | undefined,
): WorkspaceScenario {
  return firstValue(value) === "offline" ? "offline" : "normal";
}

/**
 * Membaca tab dan skenario dari query string. `?skenario=offline` dan
 * `?demo=offline` diperlakukan sama supaya tautan demo tidak rapuh.
 */
export function parseWorkspaceParams(query: WorkspaceQuery): WorkspaceParams {
  const scenario =
    parseWorkspaceScenario(query.skenario) === "offline" ||
    parseWorkspaceScenario(query.demo) === "offline"
      ? "offline"
      : "normal";
  return {
    scenario,
    tab: parseWorkspaceTab(query.tab),
  };
}
