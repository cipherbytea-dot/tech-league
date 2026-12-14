import type { Metadata } from "next";

import { CreateProjectView } from "@/components/new-project/CreateProjectView";

export const metadata: Metadata = {
  title: "Buat Proyek",
};

export default function NewProjectPage() {
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return <CreateProjectView demo={demo} />;
}
