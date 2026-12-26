/** Nama skema demo yang sama dengan data seed Sprint D. */
export const DEMO_SCHEME_NAMES = {
  "PD-2026": "Pendidikan (2026)",
  "PDP-2026": "Penelitian Dosen Pemula (2026)",
  "PPS-2026": "Pengabdian kepada Masyarakat (2026)",
  "PT-2026": "Penelitian Terapan (2026)",
} as const;

export type DemoSchemeCode = keyof typeof DEMO_SCHEME_NAMES;
