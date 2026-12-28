"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { ApiError } from "@/lib/api/client";
import { deleteProject } from "@/lib/api/history";
import type { ProjectListItem } from "@/lib/api/types";
import { APP_HOME_PATH } from "@/lib/auth/guards";
import { isTokenValid } from "@/lib/auth/token";

const DEMO_DELETE_NOTICE =
  "Mode demo: penghapusan proyek disimulasikan tanpa menyimpan data.";

export interface HomeDeleteController {
  selected: ProjectListItem | null;
  pending: boolean;
  notice: string | null;
  actionError: string | null;
  requestDelete: (project: ProjectListItem) => void;
  close: () => void;
  confirm: () => Promise<void>;
}

export function useHomeDelete(
  demo: boolean,
  deletedNotice: boolean,
  onDeleted: () => void,
): HomeDeleteController {
  const router = useRouter();
  const [selected, setSelected] = useState<ProjectListItem | null>(null);
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<string | null>(
    deletedNotice ? "Proyek dihapus." : null,
  );
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (deletedNotice) {
      router.replace(APP_HOME_PATH);
    }
  }, [deletedNotice, router]);

  async function confirm() {
    if (!selected) {
      return;
    }
    setPending(true);
    setActionError(null);
    try {
      if (demo && !isTokenValid()) {
        setNotice(DEMO_DELETE_NOTICE);
      } else {
        await deleteProject(selected.id);
        setNotice("Proyek dihapus.");
        onDeleted();
      }
      setSelected(null);
    } catch (cause) {
      setActionError(
        cause instanceof ApiError
          ? cause.message
          : "Proyek gagal dihapus. Periksa koneksi lalu coba lagi.",
      );
      setSelected(null);
    } finally {
      setPending(false);
    }
  }

  return {
    selected,
    pending,
    notice,
    actionError,
    requestDelete: setSelected,
    close: () => setSelected(null),
    confirm,
  };
}
