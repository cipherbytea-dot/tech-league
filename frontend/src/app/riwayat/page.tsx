import type { Metadata } from "next";

import { ProjectRedirect } from "@/components/projects/ProjectRedirect";

export const metadata: Metadata = {
  title: "Riwayat Versi",
};

/** Riwayat tanpa proyek membuka proyek terbaru atau empty state. */
export default function HistoryEntryPage() {
  return <ProjectRedirect section="riwayat" />;
}
