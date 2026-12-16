import { IconDocument, IconUpload } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import { formatFileSize } from "@/lib/approvals/format";
import type { ApprovalGateData } from "@/lib/approvals/model";

interface EndorsementCardProps {
  data: ApprovalGateData;
  canUpload: boolean;
  busy: boolean;
  onOpenUpload: () => void;
}

export function EndorsementCard({
  data,
  canUpload,
  busy,
  onOpenUpload,
}: EndorsementCardProps) {
  const endorsement = data.endorsement;
  const uploaded = endorsement.uploaded;

  return (
    <article
      className={`card-surface p-gutter-md sm:p-gutter-lg ${
        uploaded ? "" : "border-error"
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-2">
          <input
            aria-label="Status halaman pengesahan"
            checked={uploaded}
            className="mt-1 size-4 shrink-0 accent-primary"
            disabled
            readOnly
            type="checkbox"
          />
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-serif text-title-md text-on-surface sm:text-title-lg">
                Lampirkan halaman pengesahan bertanda tangan
              </h3>
              <StatusBadge tone={uploaded ? "success" : "error"}>
                {uploaded ? "Disetujui" : "Wajib Lengkap"}
              </StatusBadge>
            </div>
            <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
              Panduan hal. 4 ·{" "}
              {uploaded
                ? `Terlampir di ${endorsement.versionLabel ?? data.nextVersion}`
                : `Belum ada di ${data.draftVersion}`}
            </p>
          </div>
        </div>
        {canUpload ? (
          <button
            className="inline-flex shrink-0 items-center gap-2 rounded-full border border-outline-variant bg-surface-container-lowest px-4 py-1.5 text-label-sm text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-60"
            disabled={busy}
            onClick={onOpenUpload}
            type="button"
          >
            <IconUpload className="size-4" />
            {uploaded ? "Ganti PDF Pengesahan" : "Unggah PDF Pengesahan"}
          </button>
        ) : null}
      </div>

      {uploaded ? (
        <div className="mt-4 space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-md border border-error bg-error-container/50 px-3 py-2">
              <p className="text-label-sm text-error">Lama ({data.draftVersion})</p>
              <p className="mt-1 text-body-sm text-on-surface">
                Belum ada halaman pengesahan
              </p>
            </div>
            <div className="rounded-md border border-success bg-success-container/50 px-3 py-2">
              <p className="text-label-sm text-success">
                Baru ({data.nextVersion} · Terlampir)
              </p>
              <p className="mt-1 flex items-start gap-1.5 break-words text-body-sm text-on-surface">
                <IconDocument className="mt-0.5 size-4 shrink-0" />
                <span>
                  {endorsement.filename}
                  {endorsement.sizeBytes !== null
                    ? ` (${formatFileSize(endorsement.sizeBytes)})`
                    : ""}
                </span>
              </p>
            </div>
          </div>
          {endorsement.note ? (
            <p className="rounded-md border border-outline-variant bg-surface-container-low px-3 py-2 text-body-sm text-on-surface-variant">
              Catatan Pengusul: {endorsement.note}
            </p>
          ) : null}
        </div>
      ) : (
        <p className="mt-4 text-body-sm text-on-surface-variant">
          Berkas akhir tidak dapat disahkan sebelum halaman pengesahan dengan
          tanda tangan Ketua LPPM dilampirkan ke paket proposal.
        </p>
      )}
    </article>
  );
}
