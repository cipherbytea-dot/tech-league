"use client";

import Link from "next/link";

import { AuthAlert } from "@/components/auth/AuthAlert";
import { AuthBrandBar } from "@/components/auth/AuthBrandBar";
import {
  UnderlineField,
  UnderlinePasswordField,
} from "@/components/auth/UnderlineField";
import {
  AUTH_LINK,
  AUTH_PRIMARY_BUTTON,
} from "@/components/auth/authStyles";
import {
  IconArrowRight,
  IconLock,
  IconMail,
  IconUser,
} from "@/components/icons";
import { PrivacyDialog } from "@/components/layout/PrivacyDialog";
import { useRegisterForm } from "@/lib/auth/useRegisterForm";

const STRENGTH_LABELS = ["Lemah", "Cukup", "Kuat", "Sangat Kuat"];

function StrengthBar({ value }: { value: number }) {
  const level = Math.min(Math.floor(value / 25), 4);
  const width = `${value}%`;
  return (
    <div className="mt-1 w-full bg-surface-container-low rounded-full h-1.5 overflow-hidden">
      <div
        className={`h-full transition-all duration-200 ease-out ${
          level <= 1
            ? "bg-error"
            : level === 2
            ? "bg-warning"
            : level === 3
            ? "bg-primary-container"
            : "bg-success"
        }`}
        style={{ width }}
      />
    </div>
  );
}

export function RegisterView() {
  const form = useRegisterForm();
  return (
    <div className="w-full max-w-[1080px]">
      <AuthBrandBar />
        <div className="overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest lg:grid lg:min-h-[500px] lg:grid-cols-2">
          <div className="relative hidden flex-col justify-center bg-primary px-10 py-12 text-on-primary [clip-path:polygon(0_0,100%_0,91%_100%,0_100%)] lg:flex lg:px-14 lg:py-14">
            <h2 className="font-serif text-[38px] font-bold uppercase leading-[44px] tracking-[-0.5px]">
              Selamat Datang Kembali!
            </h2>
            <p className="mt-3 max-w-[320px] text-[14px] leading-[22px] text-on-primary-container">
              Sudah terdaftar sebagai peneliti? Silakan masuk dengan akun
              institusi Anda.
            </p>
            <Link
              className="mt-6 inline-flex items-center gap-2 self-start rounded-full border border-on-primary/80 px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
              href="/login"
            >
              Masuk
              <IconArrowRight className="size-4" />
            </Link>
          </div>
          <div className="flex flex-col justify-center px-6 py-7 sm:px-8 lg:px-12 lg:py-11">
            <h1 className="font-serif text-[32px] font-bold leading-[38px] tracking-[-0.25px] text-on-surface">
              Buat Akun
            </h1>
            <form className="mt-6 space-y-5" noValidate onSubmit={form.submit}>
              {form.formError ? (
                <AuthAlert tone="error">{form.formError}</AuthAlert>
              ) : null}
              <UnderlineField
                autoComplete="name"
                error={form.errors.fullName}
                icon={<IconUser className="size-4" />}
                id="register-name"
                label="Nama Pengguna"
                onChange={form.setFullName}
                placeholder="Nama Pengguna"
                value={form.fullName}
              />
              <UnderlineField
                autoComplete="email"
                error={form.errors.email}
                icon={<IconMail className="size-4" />}
                id="register-email"
                label="Email"
                onChange={form.setEmail}
                placeholder="Email"
                type="email"
                value={form.email}
              />
              <UnderlinePasswordField
                autoComplete="new-password"
                error={form.errors.password}
                icon={<IconLock className="size-4" />}
                id="register-password"
                label="Buat kata sandi"
                onChange={form.setPassword}
                placeholder="Buat Kata Sandi (min. 8 karakter)"
                value={form.password}
              />
              {form.password.length > 0 && (
                <div className="space-y-1">
                  <StrengthBar value={form.passwordStrength} />
                  <p className="text-[10px] leading-[14px] text-on-surface-variant font-medium">
                    {STRENGTH_LABELS[Math.min(Math.floor(form.passwordStrength / 25), 4)]}
                  </p>
                </div>
              )}
              <div>
                <div className="flex items-start gap-2.5 text-[11px] leading-[16px] text-on-surface-variant">
                  <input
                    aria-describedby={form.errors.consent ? "register-consent-error" : undefined}
                    aria-invalid={Boolean(form.errors.consent)}
                    checked={form.consent}
                    className="mt-0.5 size-3.5 shrink-0 accent-primary"
                    id="register-consent"
                    onChange={(event) => form.setConsent(event.target.checked)}
                    type="checkbox"
                  />
                  <div>
                    <label htmlFor="register-consent">
                      Saya menyetujui{" "}
                    </label>
                    <PrivacyDialog
                      className="font-bold text-primary underline decoration-outline-variant underline-offset-2 hover:decoration-primary"
                      label="Kebijakan Privasi"
                    />
                    <span> (berkas tidak melatih AI &amp; terhapus otomatis 7 hari).</span>
                  </div>
                </div>
                {form.errors.consent ? (
                  <p className="mt-1 text-body-sm text-error" id="register-consent-error" role="alert">
                    {form.errors.consent}
                  </p>
                ) : null}
              </div>
              <button className={AUTH_PRIMARY_BUTTON} disabled={form.submitting} type="submit">
                {form.submitting ? "Memproses…" : "Daftar"}
              </button>
            </form>
            <p className="mt-3 text-center text-[11.5px] leading-[18px] text-on-surface-variant">
              Sudah punya akun?{" "}
              <Link className={AUTH_LINK} href="/login">Masuk</Link>
            </p>
          </div>
        </div>
        <p className="mt-5 text-center font-mono text-[11px] font-medium leading-[16px] text-on-surface-variant lg:hidden">
          Simpan otomatis 7 hari · Tidak melatih AI
        </p>
    </div>
  );
}
