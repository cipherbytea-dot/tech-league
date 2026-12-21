import type { Metadata } from "next";

import { EmptyHistoryState } from "@/components/history/EmptyHistoryState";

export const metadata: Metadata = {
  title: "Riwayat Versi",
};

/**
 * Riwayat tanpa proyek. Akun baru belum punya proyek, jadi tautan sidebar
 * berakhir di empty state ini, bukan di Ruang Kerja atau data demo.
 */
export default function EmptyHistoryPage() {
  return <EmptyHistoryState />;
}
