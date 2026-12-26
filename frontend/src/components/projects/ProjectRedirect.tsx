"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { EmptyHistoryState } from "@/components/history/EmptyHistoryState";
import { EmptyWorkspaceView } from "@/components/workspace/EmptyWorkspaceView";
import { listProjects } from "@/lib/api/projects";
import { latestProject, projectSectionHref } from "@/lib/projects/select";

interface ProjectRedirectProps {
  section: "ruang-kerja" | "riwayat";
}

export function ProjectRedirect({ section }: ProjectRedirectProps) {
  const router = useRouter();
  const [empty, setEmpty] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const response = await listProjects({ limit: 100 });
        const latest = latestProject(response.items);
        if (cancelled) {
          return;
        }
        if (latest) {
          router.replace(projectSectionHref(latest.id, section));
          return;
        }
      } catch {
        // Daftar gagal dimuat: tampilkan empty state yang sama dengan akun kosong.
      }
      if (!cancelled) {
        setEmpty(true);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [router, section]);

  if (empty) {
    return section === "ruang-kerja" ? (
      <EmptyWorkspaceView />
    ) : (
      <EmptyHistoryState />
    );
  }
  return (
    <p className="mx-auto max-w-[1280px] px-page-margin py-gutter-xl text-body-md text-on-surface-variant">
      Membuka proyek terbaru...
    </p>
  );
}
