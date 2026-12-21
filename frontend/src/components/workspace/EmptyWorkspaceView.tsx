import { EmptyStatePanel } from "@/components/empty/EmptyStatePanel";
import { IconFolderOpen } from "@/components/icons";

/**
 * Empty state Ruang Kerja untuk akun yang belum punya proyek. Mengikuti pola
 * Beranda kosong: satu penjelasan singkat dan satu ajakan membuat proyek.
 */
export function EmptyWorkspaceView() {
  return (
    <EmptyStatePanel
      body="Ruang Kerja berisi pemeriksaan proposal Anda. Buat proyek pertama, lalu jalankan pemeriksaan untuk melihat temuan, daftar pustaka, dan rencana kerja di sini."
      icon={IconFolderOpen}
      title="Belum Ada Proyek"
    />
  );
}
