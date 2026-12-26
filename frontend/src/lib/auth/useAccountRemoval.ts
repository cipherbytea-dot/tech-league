"use client";

import { useState } from "react";

import { listLoginAccounts } from "./demoAccounts";
import { removeLoginAccount } from "./removeAccount";

export interface AccountRemovalController {
  accounts: ReturnType<typeof listLoginAccounts>;
  target: string | null;
  pending: boolean;
  error: string | null;
  notice: string | null;
  requestRemove: (email: string) => void;
  closeDialog: () => void;
  confirmRemove: () => Promise<void>;
}

export function useAccountRemoval(): AccountRemovalController {
  const [accounts, setAccounts] = useState(() => listLoginAccounts());
  const [target, setTarget] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  function requestRemove(email: string) {
    setTarget(email);
    setError(null);
    setNotice(null);
  }

  function closeDialog() {
    if (pending) {
      return;
    }
    setTarget(null);
    setError(null);
  }

  async function confirmRemove() {
    if (!target || pending) {
      return;
    }
    setPending(true);
    setError(null);
    setNotice(null);
    try {
      const result = await removeLoginAccount(target);
      if (result.status === "failed") {
        setError(result.message);
        return;
      }
      setTarget(null);
      setAccounts(listLoginAccounts());
      setNotice(result.message);
    } catch {
      setError(
        "Akun belum dapat diperbarui di peramban ini. Coba lagi beberapa saat lagi.",
      );
    } finally {
      setPending(false);
    }
  }

  return {
    accounts,
    closeDialog,
    confirmRemove,
    error,
    notice,
    pending,
    requestRemove,
    target,
  };
}
