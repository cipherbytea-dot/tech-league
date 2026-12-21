import { EmptyStatePanel } from "@/components/empty/EmptyStatePanel";
import { IconShield } from "@/components/icons";

/**
 * Empty state Persetujuan Final untuk akun yang belum punya proyek.
 */
export function EmptyApprovalsState() {
  return (
    <EmptyStatePanel
      body="Persetujuan Final muncul setelah pemeriksaan selesai dan Anda mengajukan proposal. Buat proyek pertama untuk memulai."
      icon={IconShield}
      title="Belum Ada Persetujuan Final"
    />
  );
}
