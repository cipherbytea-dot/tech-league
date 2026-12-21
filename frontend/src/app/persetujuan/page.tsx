import type { Metadata } from "next";

import { EmptyApprovalsState } from "@/components/approvals/EmptyApprovalsState";

export const metadata: Metadata = {
  title: "Persetujuan Final",
};

/**
 * Persetujuan Final tanpa proyek. Akun baru belum punya proyek, jadi tautan
 * sidebar berakhir di empty state ini, bukan di Ruang Kerja atau data demo.
 */
export default function EmptyApprovalsPage() {
  return <EmptyApprovalsState />;
}
