"use client";

import { useState } from "react";

import { IconCheckCircle } from "@/components/icons";
import {
  canApproveAllLegacy,
  canSubmitFinalApproval,
  type ApprovalActionResult,
  type ApprovalData,
} from "@/lib/approvals/model";

import { ApproveAllDialog } from "./ApproveAllDialog";
import { DecidedApprovalCard } from "./DecidedApprovalCard";
import { SetujuFinalApprovalButton } from "./SetujuFinalApprovalButton";

interface FinalApprovalCardProps {
  data: ApprovalData;
  confirmed: boolean;
  busy: boolean;
  onConfirmedChange: (confirmed: boolean) => void;
  onSubmit: () => void;
  onSubmitConfirmed: () => Promise<ApprovalActionResult>;
  onApproveAll: () => void;
}

export function FinalApprovalCard({
  data,
  confirmed,
  busy,
  onConfirmedChange,
  onSubmit,
  onSubmitConfirmed,
  onApproveAll,
}: FinalApprovalCardProps) {
  const [bulkOpen, setBulkOpen] = useState(false);

  if (!data.pendingApproval) {
    return <DecidedApprovalCard data={data} />;
  }

  const canSubmit = canSubmitFinalApproval(data, confirmed) && !busy;
  const empty = data.findings.length === 0;
  const legacyBulk = canApproveAllLegacy(data);

  return (
    <section className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-label-lg text-on-surface">Persetujuan Final</h2>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {data.researcherName}
        </span>
      </div>

      <label className="mt-3 flex items-start gap-2 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2.5 text-body-sm text-on-surface">
        <input
          checked={confirmed}
          className="mt-0.5 size-4 shrink-0 accent-primary"
          disabled={busy}
          onChange={(event) => onConfirmedChange(event.target.checked)}
          type="checkbox"
        />
        <span>
          {empty
            ? `Saya memahami tidak ada temuan terbuka dan menyetujui agen melanjutkan pembuatan berkas ${data.nextVersion}.`
            : `Saya telah memeriksa perbandingan lama dan baru di samping serta menyetujui keputusan ini diterapkan ke berkas ${data.nextVersion}.`}
        </span>
      </label>

      <button
        className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-full bg-primary px-5 py-2.5 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
        disabled={!canSubmit}
        onClick={onSubmit}
        type="button"
      >
        <IconCheckCircle className="size-4" />
        {busy ? "Menyimpan..." : "Simpan Persetujuan Final"}
      </button>

      <SetujuFinalApprovalButton
        busy={busy}
        data={data}
        onSubmit={onSubmitConfirmed}
      />

      {legacyBulk ? (
        <button
          className="mt-2 inline-flex w-full items-center justify-center rounded-full border border-outline-variant px-5 py-2 text-label-md text-primary transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-60"
          disabled={busy}
          onClick={() => setBulkOpen(true)}
          type="button"
        >
          Setujui Semua ({data.findings.length} temuan)
        </button>
      ) : null}

      <p className="mt-2 text-body-sm text-on-surface-variant">
        {empty
          ? "Persetujuan tanpa keputusan dicatat di audit lalu agen melanjutkan."
          : "Setelah disimpan, agen membuat revisi dan paket final tanpa menunggu langkah lain."}
      </p>

      <ApproveAllDialog
        busy={busy}
        count={data.findings.length}
        onClose={() => setBulkOpen(false)}
        onConfirm={() => {
          setBulkOpen(false);
          onApproveAll();
        }}
        open={bulkOpen}
      />
    </section>
  );
}
