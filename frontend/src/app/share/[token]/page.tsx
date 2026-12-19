import { Metadata } from "next";
import { notFound } from "next/navigation";

import { getSharedProject } from "@/lib/api/share";
import { SharedProjectView } from "@/components/share/SharedProjectView";

interface SharePageProps {
  params: Promise<{ token: string }>;
}

export async function generateMetadata({ params }: SharePageProps): Promise<Metadata> {
  const { token } = await params;
  try {
    const data = await getSharedProject(token);
    return {
      title: `${data.project.title} — Telisik`,
      description: `Ringkasan pemeriksaan proposal ${data.project.scheme_name}`,
      robots: "noindex",
    };
  } catch {
    return { title: "Tautan tidak valid — Telisik", robots: "noindex" };
  }
}

export default async function SharePage({ params }: SharePageProps) {
  const { token } = await params;
  let data: Awaited<ReturnType<typeof getSharedProject>>;
  try {
    data = await getSharedProject(token);
  } catch (error) {
    if (error instanceof Error && "status" in error && (error as { status: number }).status === 404) {
      notFound();
    }
    if (error instanceof Error && "status" in error && (error as { status: number }).status === 410) {
      return <ShareRevokedView />;
    }
    throw error;
  }
  return <SharedProjectView data={data} token={token} />;
}

function ShareRevokedView() {
  return (
    <div className="mx-auto w-full max-w-[720px] px-page-margin py-gutter-xl text-center">
      <h1 className="font-serif text-display-lg text-on-surface">Tautan sudah dicabut</h1>
      <p className="mt-4 text-body-md text-on-surface-variant">
        Pemilik proyek telah mencabut tautan baca-saja ini.
      </p>
      <p className="mt-2 text-body-sm text-on-surface-variant">
        Jika Anda berhak mengakses proyek ini, hubungi peneliti untuk tautan baru.
      </p>
    </div>
  );
}
