import type { ApprovalScenario } from "./model";

export interface ApprovalQuery {
  peran?: string | string[];
  skenario?: string | string[];
}

export interface ApprovalParams {
  scenario: ApprovalScenario;
}

const SCENARIOS: readonly ApprovalScenario[] = ["menunggu", "terkirim"];

const LEGACY_SCENARIOS: Record<string, ApprovalScenario> = {
  pengusul: "menunggu",
  peninjau: "menunggu",
  ditolak: "menunggu",
};

function firstValue(value: string | string[] | undefined): string | null {
  if (Array.isArray(value)) {
    return value[0] ?? null;
  }
  return value ?? null;
}

function parseScenario(
  value: string | string[] | undefined,
): ApprovalScenario | null {
  const raw = firstValue(value);
  if (!raw) {
    return null;
  }
  if ((SCENARIOS as readonly string[]).includes(raw)) {
    return raw as ApprovalScenario;
  }
  return LEGACY_SCENARIOS[raw] ?? null;
}

/** Membaca skenario demo Persetujuan Final; nilai tak dikenal kembali ke menunggu. */
export function parseApprovalParams(query: ApprovalQuery): ApprovalParams {
  return { scenario: parseScenario(query.skenario) ?? "menunggu" };
}
