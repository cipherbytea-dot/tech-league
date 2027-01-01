"use client";

import Link from "next/link";
import { useState } from "react";

import { AccountPicker } from "@/components/auth/AccountPicker";
import { AuthAlert } from "@/components/auth/AuthAlert";
import { AuthBrandBar } from "@/components/auth/AuthBrandBar";
import { LoginCredentialsForm } from "@/components/auth/LoginCredentialsForm";
import { LoginHeroPanel } from "@/components/auth/LoginHeroPanel";
import { RemoveAccountDialog } from "@/components/auth/RemoveAccountDialog";
import { AUTH_LINK, AUTH_SMALL_LINK } from "@/components/auth/authStyles";
import type { LoginAccount } from "@/lib/auth/demoAccounts";
import { useAccountRemoval } from "@/lib/auth/useAccountRemoval";
import { useLoginForm } from "@/lib/auth/useLoginForm";

interface LoginViewProps {
  next: string | null;
  reset: boolean;
}

export function LoginView({ next, reset }: LoginViewProps) {
  const form = useLoginForm(next);
  const removal = useAccountRemoval();
  const [accountsOpen, setAccountsOpen] = useState(false);

  function pickAccount(account: LoginAccount) {
    form.setCredentials(account.email, account.password ?? "");
    setAccountsOpen(false);
  }

  return (
    <div className="w-full max-w-[1080px]">
      <AuthBrandBar />
      <div className="overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest lg:grid lg:min-h-[500px] lg:grid-cols-2">
        <div className="flex flex-col justify-center px-6 py-7 sm:px-8 lg:px-12 lg:py-11">
          {reset || removal.notice ? (
            <div className="mb-4 space-y-2">
              {reset ? (
                <AuthAlert tone="success">
                  Kata sandi berhasil diubah. Silakan masuk.
                </AuthAlert>
              ) : null}
              {removal.notice ? (
                <AuthAlert tone="success">{removal.notice}</AuthAlert>
              ) : null}
            </div>
          ) : null}
          <div className="flex items-start justify-between gap-3">
            <div>
              <h1 className="font-serif text-[32px] font-bold leading-[38px] tracking-[-0.25px] text-on-surface">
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
              demo={removal.accounts.demo}
              onClose={() => setAccountsOpen(false)}
              onPick={pickAccount}
              onRemove={removal.requestRemove}
              registered={removal.accounts.registered}
            />
          ) : null}
          <LoginCredentialsForm form={form} />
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
        <LoginHeroPanel />
      </div>
      <p className="mt-5 text-center font-mono text-[11px] font-medium leading-[16px] text-on-surface-variant lg:hidden">
        Simpan otomatis 7 hari · Tidak melatih AI
      </p>
      <RemoveAccountDialog
        email={removal.target}
        error={removal.error}
        onClose={removal.closeDialog}
        onConfirm={() => {
          void removal.confirmRemove();
        }}
        pending={removal.pending}
      />
    </div>
  );
}
