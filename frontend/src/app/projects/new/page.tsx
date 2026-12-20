import type { Metadata } from "next";

import { CreateProjectView } from "@/components/new-project/CreateProjectView";
import { hasValidServerSession } from "@/lib/auth/server-session";

export const metadata: Metadata = {
  title: "Buat Proyek",
};

export default async function NewProjectPage() {
  const demo =
    process.env.NEXT_PUBLIC_TRACKING_DEMO === "1" &&
    !(await hasValidServerSession());

  return <CreateProjectView demo={demo} />;
}
