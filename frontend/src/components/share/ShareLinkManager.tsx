"use client";

import { useState } from "react";

import { IconCopy, IconLink, IconTrash, IconX } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import { formatWibDateTime, shortWibClock } from "@/lib/approvals/format";
import { newIdempotencyKey } from "@/lib/approvals/ids";
import { createShareLink, listShareLinks, revokeShareLink } from "@/lib/api/share";
import { approvalErrorMessage } from "@/lib/approvals/errors";
import type { ShareLink } from "@/lib/api/types";

interface ShareLinkManagerProps {
  projectId: string;
}

export function ShareLinkManager({ projectId }: ShareLinkManagerProps) {
  const [items, setItems] = useState<ShareLink[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [revoking, setRevoking] = useState<string | null>(null);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [createDays, setCreateDays] = useState(7);
  const [createdToken, setCreatedToken] = useState<{ token: string; url: string } | null>(null);

  const load = async () => {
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
  };

  const handleCreate = async () => {
    setCreating(true);
    try {
      const response = await createShareLink(
        projectId,
        { expires_in_days: createDays },
        newIdempotencyKey("share-link"),
      );
      setCreatedToken({ token: response.token, url: response.url });
      setShowCreateDialog(false);
      await load();
    } catch (err) {
      setError(approvalErrorMessage(err, "Gagal membuat tautan."));
    } finally {
      setCreating(false);
    }
  };

  const handleRevoke = async (id: string) => {
    setRevoking(id);
    try {
      await revokeShareLink(id);
      await load();
    } catch (err) {
      setError(approvalErrorMessage(err, "Gagal mencabut tautan."));
    } finally {
      setRevoking(null);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  return (
    <section className="card-surface p-gutter-md">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-serif text-headline-sm text-on-surface">Tautan Baca-Saja</h2>
        <button
          className="inline-flex items-center gap-2 rounded-full bg-primary px-4 py-2 text-label-sm text-on-primary transition-colors hover:bg-primary-container disabled:opacity-60"
          disabled={creating}
          onClick={() => setShowCreateDialog(true)}
          type="button"
        >
          <IconLink className="size-4" />
          Buat Tautan Baru
        </button>
      </div>

      {error && (
        <div className="mt-3 rounded-md border-error bg-error-container/50 p-3 text-body-sm text-error" role="alert">
          {error}
        </div>
      )}

      {loading ? (
        <div className="mt-3 text-center text-body-sm text-on-surface-variant">Memuat...</div>
      ) : items.length === 0 ? (
        <div className="mt-3 text-center text-body-sm text-on-surface-variant">
          Belum ada tautan baca-saja. Buat tautan untuk berbagi pratinjau proyek tanpa login.
        </div>
      ) : (
        <div className="mt-3 space-y-3">
          {items.map((item) => (
            <article
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-outline-variant bg-surface-container-low p-3"
            >
              <div className="min-w-0 flex-1 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <code className="font-mono text-mono-sm bg-surface-container px-1.5 py-0.5 rounded">{item.id.slice(0, 8)}…</code>
                  <StatusBadge tone={item.revoked_at ? "neutral" : "success"}>
                    {item.revoked_at ? "Dicabut" : "Aktif"}
                  </StatusBadge>
                </div>
                <p className="font-mono text-mono-sm text-on-surface-variant">
                  Dibuat: {formatWibDateTime(item.created_at)}
                  {item.revoked_at ? ` · Dicabut: ${formatWibDateTime(item.revoked_at)}` : ` · Kedaluwasa: ${shortWibClock(formatWibDateTime(item.expires_at))}`}
                </p>
              </div>
              {!item.revoked_at ? (
                <button
                  className="inline-flex items-center gap-2 rounded-full border border-error bg-error-container/50 px-3 py-1.5 text-label-sm text-error transition-colors hover:bg-error-container disabled:opacity-60"
                  disabled={revoking === item.id}
                  onClick={() => handleRevoke(item.id)}
                  type="button"
                >
                  <IconTrash className="size-4" />
                  {revoking === item.id ? "Mencabut…" : "Cabut"}
                </button>
              ) : (
                <span className="font-mono text-mono-sm text-on-surface-variant">Tautan tidak aktif</span>
              )}
            </article>
          ))}
        </div>
      )}

      {showCreateDialog && (
        <ShareCreateDialog
          days={createDays}
          onDaysChange={setCreateDays}
          onSubmit={handleCreate}
          onCancel={() => setShowCreateDialog(false)}
          submitting={creating}
        />
      )}

      {createdToken && (
        <ShareCreatedDialog
          token={createdToken.token}
          url={createdToken.url}
          onClose={() => setCreatedToken(null)}
          onCopy={copyToClipboard}
        />
      )}
    </section>
  );
}

function ShareCreateDialog({
  days,
  onDaysChange,
  onSubmit,
  onCancel,
  submitting,
}: {
  days: number;
  onDaysChange: (d: number) => void;
  onSubmit: () => Promise<void>;
  onCancel: () => void;
  submitting: boolean;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="w-full max-w-md rounded-xl bg-surface-container-lowest p-6 shadow-xl">
        <h3 className="font-serif text-headline-md text-on-surface">Buat Tautan Baca-Saja</h3>
        <p className="mt-2 text-body-sm text-on-surface-variant">
          Tautan ini memungkinkan akses baca-saja ke ringkasan proyek tanpa login.
          Token hanya ditampilkan sekali.
        </p>
        <div className="mt-4 space-y-4">
          <div>
            <label className="block text-label-sm text-on-surface-variant">Masa berlaku (hari)</label>
            <input
              type="number"
              min={1}
              max={30}
              value={days}
              onChange={(e) => onDaysChange(Math.max(1, Math.min(30, parseInt(e.target.value) || 7)))}
              className="mt-1 w-full rounded-md border border-outline-variant bg-surface-container px-3 py-2 text-body-md text-on-surface"
              disabled={submitting}
            />
            <p className="mt-1 text-body-xs text-on-surface-variant">1–30 hari (default 7). Dibatasi oleh masa simpan proyek.</p>
          </div>
        </div>
        <div className="mt-6 flex justify-end gap-3">
          <button
            className={SECONDARY_CLASS}
            onClick={onCancel}
            type="button"
            disabled={submitting}
          >
            Batal
          </button>
          <button
            className={PRIMARY_CLASS}
            onClick={onSubmit}
            type="button"
            disabled={submitting}
          >
            {submitting ? "Membuat…" : "Buat Tautan"}
          </button>
        </div>
      </div>
    </div>
  );
}

function ShareCreatedDialog({
  token,
  url,
  onClose,
  onCopy,
}: {
  token: string;
  url: string;
  onClose: () => void;
  onCopy: (text: string) => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="w-full max-w-md rounded-xl bg-surface-container-lowest p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h3 className="font-serif text-headline-md text-on-surface">Tautan Dibuat</h3>
          <button className="size-8 rounded-full hover:bg-surface-container" onClick={onClose} aria-label="Tutup">
            <IconX className="size-5" />
          </button>
        </div>
        <p className="mt-2 text-body-sm text-on-surface-variant">
          Token hanya ditampilkan sekali. Simpan dengan aman.
        </p>
        <div className="mt-4 space-y-3">
          <div>
            <label className="block text-label-sm text-on-surface-variant">Token</label>
            <div className="mt-1 flex items-center gap-2">
              <input
                readOnly
                value={token}
                className="flex-1 rounded-md border border-outline-variant bg-surface-container px-3 py-2 font-mono text-mono-sm text-on-surface"
              />
              <button className={SECONDARY_CLASS} onClick={() => onCopy(token)} type="button">
                <IconCopy className="size-4" /> Salin
              </button>
            </div>
          </div>
          <div>
            <label className="block text-label-sm text-on-surface-variant">URL Publik</label>
            <div className="mt-1 flex items-center gap-2">
              <input
                readOnly
                value={url}
                className="flex-1 rounded-md border border-outline-variant bg-surface-container px-3 py-2 font-mono text-mono-sm text-on-surface"
              />
              <button className={SECONDARY_CLASS} onClick={() => onCopy(url)} type="button">
                <IconCopy className="size-4" /> Salin
              </button>
            </div>
          </div>
        </div>
        <div className="mt-6 flex justify-end">
          <button className={PRIMARY_CLASS} onClick={onClose} type="button">
            Selesai
          </button>
        </div>
      </div>
    </div>
  );
}

const PRIMARY_CLASS =
  "inline-flex items-center justify-center gap-2 rounded-full bg-primary px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60";

const SECONDARY_CLASS =
  "inline-flex items-center justify-center gap-2 rounded-full border border-outline-variant px-5 py-2 text-label-lg text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed";
