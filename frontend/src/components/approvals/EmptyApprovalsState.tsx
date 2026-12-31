import { EmptyStatePanel } from "@/components/empty/EmptyStatePanel";
import { IconShield } from "@/components/icons";

/**
 * Empty state Peninjauan Hasil untuk akun yang belum punya proyek.
 */
export function EmptyApprovalsState() {
  return (
    <EmptyStatePanel
      body="Peninjauan Hasil muncul setelah pemeriksaan selesai dan Anda mengajukan proposal. Buat proyek pertama untuk memulai."
      icon={IconShield}
      title="Belum Ada Peninjauan Hasil"
    />
  );
}
