import type { RunStatus } from "@/lib/api/types";

const STREAMING_STATUSES: readonly RunStatus[] = ["queued", "running"];

/**
 * Ruang Kerja audit (2.9) dipakai setelah pemeriksaan inti selesai atau
 * menunggu Persetujuan Final; status antre/berjalan tetap memakai panel 2.6.
 */
export function isAuditWorkspaceStatus(status: RunStatus | null): boolean {
  return (
    status !== null && !(STREAMING_STATUSES as readonly string[]).includes(status)
  );
}
