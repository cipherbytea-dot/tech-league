import { EmptyStatePanel } from "@/components/empty/EmptyStatePanel";
import { IconClock } from "@/components/icons";

/**
 * Empty state Riwayat untuk akun yang belum punya proyek.
 */
export function EmptyHistoryState() {
  return (
    <EmptyStatePanel
      body="Riwayat versi, pemantauan, dan jejak audit muncul setelah pemeriksaan berjalan. Buat proyek pertama untuk memulai."
      icon={IconClock}
      title="Belum Ada Riwayat"
    />
  );
}
