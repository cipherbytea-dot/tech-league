import type { Metadata } from "next";

import { ProjectIndex } from "@/components/projects/ProjectIndex";

export const metadata: Metadata = {
  title: "Persetujuan Final",
};

/** Persetujuan Final tanpa proyek memilih proyek dari daftar nyata. */
export default function ApprovalsIndexPage() {
  return <ProjectIndex />;
}
