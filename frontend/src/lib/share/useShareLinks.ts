"use client";

import { useCallback, useState } from "react";

import { createShareLink, listShareLinks, revokeShareLink } from "@/lib/api/share";
import { newIdempotencyKey } from "@/lib/approvals/ids";
import { approvalErrorMessage } from "@/lib/approvals/errors";
import type { ShareLink, ShareLinkCreateResponse } from "@/lib/api/types";

export interface ShareLinkController {
  items: ShareLink[];
  loading: boolean;
  error: string | null;
  creating: boolean;
  revoking: string | null;
  refresh: () => void;
  create: (days?: number) => Promise<ShareLinkCreateResponse | null>;
  revoke: (id: string) => Promise<boolean>;
}

export function useShareLinks(
  projectId: string,
): ShareLinkController {
  const [items, setItems] = useState<ShareLink[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [revoking, setRevoking] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await listShareLinks(projectId, { limit: 50 });
      setItems(response.items);
    } catch (err) {
      setError(approvalErrorMessage(err, "Gagal memuat daftar tautan."));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  const refresh = useCallback(() => {
    setReloadToken((v) => v + 1);
  }, []);

  const create = useCallback(
    async (days = 7): Promise<ShareLinkCreateResponse | null> => {
      setCreating(true);
      try {
        const response = await createShareLink(
          projectId,
          { expires_in_days: days },
          newIdempotencyKey("share-link"),
        );
        await load();
        return response;
      } catch (err) {
        const msg = approvalErrorMessage(err, "Gagal membuat tautan.");
        setError(msg);
        return null;
      } finally {
        setCreating(false);
      }
    },
    [projectId, load],
  );

  const revoke = useCallback(
    async (id: string): Promise<boolean> => {
      setRevoking(id);
      try {
        await revokeShareLink(id);
        await load();
        return true;
      } catch (err) {
        setError(approvalErrorMessage(err, "Gagal mencabut tautan."));
        return false;
      } finally {
        setRevoking(null);
      }
    },
    [load],
  );

  // Trigger load when reloadToken changes
  const loadWithToken = useCallback(() => {
    load();
  }, [reloadToken]);

  return {
    creating,
    error,
    items,
    loading,
    refresh: loadWithToken,
    create,
    revoke,
    revoking,
  };
}
