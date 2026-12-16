import type { ApprovalRole, ApprovalScenario } from "./model";

export interface ApprovalQuery {
  peran?: string | string[];
  skenario?: string | string[];
}

export interface ApprovalParams {
  role: ApprovalRole;
  scenario: ApprovalScenario;
}

const SCENARIOS: readonly ApprovalScenario[] = [
  "pengusul",
  "peninjau",
  "terkirim",
  "ditolak",
];

function firstValue(value: string | string[] | undefined): string | null {
  if (Array.isArray(value)) {
    return value[0] ?? null;
  }
  return value ?? null;
}

function parseRole(value: string | string[] | undefined): ApprovalRole | null {
  const raw = firstValue(value);
  if (raw === "pengusul" || raw === "peninjau") {
    return raw;
  }
  return null;
}

function parseScenario(
  value: string | string[] | undefined,
): ApprovalScenario | null {
  const raw = firstValue(value);
  if (raw && (SCENARIOS as readonly string[]).includes(raw)) {
    return raw as ApprovalScenario;
  }
  return null;
}

/**
 * Membaca peran dan skenario demo. `?peran=peninjau` tanpa skenario memilih
 * tahap 2 siap ditinjau; nilai tak dikenal kembali ke pengusul tahap 1.
 */
export function parseApprovalParams(query: ApprovalQuery): ApprovalParams {
  const explicitRole = parseRole(query.peran);
  const explicitScenario = parseScenario(query.skenario);
  const scenario =
    explicitScenario ?? (explicitRole === "peninjau" ? "peninjau" : "pengusul");
  const role =
    explicitRole ?? (scenario === "pengusul" ? "pengusul" : "peninjau");
  return { role, scenario };
}
