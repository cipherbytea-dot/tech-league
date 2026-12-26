import type { Metadata } from "next";

import { ProjectRedirect } from "@/components/projects/ProjectRedirect";

export const metadata: Metadata = {
  title: "Ruang Kerja",
};

/** Ruang Kerja tanpa proyek membuka proyek terbaru atau empty state. */
export default function WorkspaceEntryPage() {
  return <ProjectRedirect section="ruang-kerja" />;
}
