import type { Metadata } from "next";

import { EmptyWorkspaceView } from "@/components/workspace/EmptyWorkspaceView";

export const metadata: Metadata = {
  title: "Ruang Kerja",
};

/**
 * Ruang Kerja tanpa proyek. Akun baru belum punya proyek, jadi tautan sidebar
 * berakhir di empty state ini, bukan di data demo.
 */
export default function EmptyWorkspacePage() {
  return <EmptyWorkspaceView />;
}
