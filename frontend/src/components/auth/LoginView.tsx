"use client";

import Link from "next/link";
import { useState } from "react";

import { AccountPicker } from "@/components/auth/AccountPicker";
import { AuthAlert } from "@/components/auth/AuthAlert";
import { AuthBrandBar } from "@/components/auth/AuthBrandBar";
import {
  UnderlineField,
  UnderlinePasswordField,
} from "@/components/auth/UnderlineField";
import {
  AUTH_LINK,
  AUTH_PRIMARY_BUTTON,
  AUTH_SMALL_LINK,
} from "@/components/auth/authStyles";
import {
  IconArrowRight,
  IconLock,
  IconUser,
} from "@/components/icons";
import { deleteCurrentUser, getCurrentUser } from "@/lib/api/auth";
import { clearAccessToken } from "@/lib/auth/token";
import { listLoginAccounts, removeRegisteredAccount, type LoginAccount } from "@/lib/auth/demoAccounts";
import { useLoginForm } from "@/lib/auth/useLoginForm";

interface LoginViewProps {
  next: string | null;
  reset: boolean;
}

export function LoginView({ next, reset }: LoginViewProps) {
  const form = useLoginForm(next);
  const locked = form.submitting || form.cooldown > 0;
  const [accountsOpen, setAccountsOpen] = useState(false);
  const [accounts, setAccounts] = useState(() => listLoginAccounts());
  const [removeTarget, setRemoveTarget] = useState<string | null>(null);
  const [showRemoveDialog, setShowRemoveDialog] = useState(false);

  function pickAccount(account: LoginAccount) {
    form.setCredentials(account.email, account.password ?? "");
    setAccountsOpen(false);
  }

  function handleRemove(email: string) {
    setRemoveTarget(email);
    setShowRemoveDialog(true);
  }

  async function handleConfirmRemove() {
    if (!removeTarget) {
      setShowRemoveDialog(false);
      return;
    }
    const email = removeTarget;
    removeRegisteredAccount(email);
    try {
      const current = await getCurrentUser();
      if (current.email === email) {
        await deleteCurrentUser();
        clearAccessToken();
      }
    } catch {
      // Tidak ada sesi saat ini; cukup hapus dari daftar set akun lokal.
    }
    setRemoveTarget(null);
    setShowRemoveDialog(false);
    setAccounts(listLoginAccounts());
  }

  function handleCancelRemove() {
    setRemoveTarget(null);
    setShowRemoveDialog(false);
  }

  return (
    <div className="w-full max-w-[900px]">
      <AuthBrandBar />
        <div className="overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest lg:grid lg:grid-cols-2">
          <div className="flex flex-col justify-center px-6 py-7 sm:px-8 lg:px-8">
            {reset ? (
              <div className="mb-4">
                <AuthAlert tone="success">
                  Kata sandi berhasil diubah. Silakan masuk.
                </AuthAlert>
              </div>
            ) : null}
            <div className="flex items-start justify-between gap-3">
              <div>
                <h1 className="font-serif text-[28px] font-bold leading-[34px] tracking-[-0.25px] text-on-surface">
                  Masuk
                </h1>
                <p className="mt-1 text-body-sm text-on-surface-variant">
                  Gunakan akun peneliti Anda.
                </p>
              </div>
              <button
                aria-controls="login-account-picker"
                aria-expanded={accountsOpen}
                className="shrink-0 rounded-full border border-outline-variant px-3 py-1 text-label-sm text-on-surface-variant transition-colors duration-100 ease-out hover:border-primary hover:text-primary"
                onClick={() => setAccountsOpen((current) => !current)}
                type="button"
              >
                Set Akun
              </button>
            </div>
            {accountsOpen ? (
              <AccountPicker
                demo={accounts.demo}
                onClose={() => setAccountsOpen(false)}
                onPick={pickAccount}
                onRemove={handleRemove}
                registered={accounts.registered}
              />
            ) : null}
            <form className="mt-5 space-y-5" noValidate onSubmit={form.submit}>
              {form.formError ? (
                <AuthAlert tone="error">
                  {form.formError}
                  {form.cooldown > 0 ? (
                    <span className="mt-1 block font-mono text-mono-sm tabular-nums">
                      Coba lagi dalam {form.cooldown} detik.
                    </span>
                  ) : null}
                </AuthAlert>
              ) : null}
              <UnderlineField
                autoComplete="email"
                error={form.errors.email}
                icon={<IconUser className="size-4" />}
                id="login-email"
                label="Email institusi"
                onChange={form.setEmail}
                placeholder="rina.kusuma@kampus.ac.id"
                type="email"
                value={form.email}
              />
              <UnderlinePasswordField
                autoComplete="current-password"
                error={form.errors.password}
                icon={<IconLock className="size-4" />}
                id="login-password"
                label="Kata sandi"
                onChange={form.setPassword}
                placeholder="Masukkan kata sandi"
                value={form.password}
              />
              <button
                className={AUTH_PRIMARY_BUTTON}
                disabled={locked}
                type="submit"
              >
                {form.cooldown > 0
                  ? `Coba lagi (${form.cooldown} detik)`
                  : form.submitting
                    ? "Memproses…"
                    : "Masuk"}
              </button>
            </form>
            <div className="mt-4 space-y-1 text-center text-[11.5px] leading-[18px] text-on-surface-variant">
              <p>
                Belum punya akun?{" "}
                <Link className={AUTH_LINK} href="/daftar">
                  Daftar
                </Link>
              </p>
              <p>
                <Link className={AUTH_SMALL_LINK} href="/lupa-sandi">
                  Lupa kata sandi?
                </Link>
              </p>
            </div>
          </div>
          <div className="relative hidden flex-col justify-center bg-primary pl-14 pr-10 py-12 text-on-primary [clip-path:polygon(7%_0,100%_0,100%_100%,0_100%)] lg:flex">
            <h2 className="font-serif text-[34px] font-bold uppercase leading-[38px] tracking-[-0.5px]">
              Halo, Peneliti!
            </h2>
            <p className="mt-3 max-w-[290px] text-[13px] leading-[21px] text-on-primary-container">
              Daftarkan akun institusi Anda untuk memeriksa format proposal dan
              memverifikasi daftar pustaka secara otomatis.
            </p>
            <Link
              className="mt-6 inline-flex items-center gap-2 self-start rounded-full border border-on-primary/80 px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
              href="/daftar"
            >
              Buat Akun
              <IconArrowRight className="size-4" />
            </Link>
          </div>
        </div>
        <p className="mt-5 text-center font-mono text-[11px] font-medium leading-[16px] text-on-surface-variant lg:hidden">
          Simpan otomatis 7 hari · Tidak melatih AI
        </p>
        {showRemoveDialog && removeTarget && (
          <div className="fixed inset-0 z-50 flex items-center justify-center">
            <div
              className="fixed inset-0 bg-black/40 backdrop-blur-sm"
              onClick={handleCancelRemove}
            />
            <div className="relative w-full max-w-sm bg-surface-container-lowest rounded-md border border-outline-variant p-6 shadow-lg">
              <h3 className="text-body-md font-bold text-on-surface mb-4">
                Hapus akun?
              </h3>
              <p className="text-body-sm text-on-surface-variant mb-6">
                Akun{" "}
                <strong className="text-on-surface">{removeTarget}</strong>{" "}
                akan dihapus dari daftar set akun.
              </p>
              <div className="flex gap-3">
                <button
                  className="flex-1 rounded-md border border-outline-variant px-4 py-2 text-body-sm text-on-surface-variant hover:bg-surface-container-low"
                  onClick={handleCancelRemove}
                  type="button"
                >
                  Batal
                </button>
                <button
                  className="flex-1 rounded-md bg-error px-4 py-2 text-body-sm text-on-error hover:bg-error-container"
                  onClick={handleConfirmRemove}
                  type="button"
                >
                  Ya, hapus
                </button>
              </div>
            </div>
          </div>
        )}
    </div>
  );
}
