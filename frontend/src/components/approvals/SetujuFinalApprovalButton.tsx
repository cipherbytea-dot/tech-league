"use client";

import { useState } from "react";

import type {
  ApprovalActionResult,
  ApprovalData,
} from "@/lib/approvals/model";

import { ConfirmFinalApprovalDialog } from "./ConfirmFinalApprovalDialog";

interface SetujuFinalApprovalButtonProps {
  busy: boolean;
  data: ApprovalData;
  onSubmit: () => Promise<ApprovalActionResult>;
}

export function SetujuFinalApprovalButton({
  busy,
  data,
  onSubmit,
}: SetujuFinalApprovalButtonProps) {
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleConfirm() {
    setError(null);
    const result = await onSubmit();
    if (!result.ok) {
      setError(result.error);
      return;
    }
    setOpen(false);
  }

  return (
    <>
      <button
        className="mt-2 inline-flex w-full items-center justify-center gap-2 rounded-full border border-primary bg-surface-container-lowest px-5 py-2 text-label-md text-primary transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-60"
        disabled={busy}
        onClick={() => {
          setError(null);
          setOpen(true);
        }}
        type="button"
      >
        Setuju
      </button>
      <ConfirmFinalApprovalDialog
        busy={busy}
        data={data}
        error={error}
        onClose={() => {
          if (!busy) {
            setOpen(false);
          }
        }}
        onConfirm={() => {
          void handleConfirm();
        }}
        open={open}
      />
    </>
  );
}
