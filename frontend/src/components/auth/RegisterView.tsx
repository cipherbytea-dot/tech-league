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
  IconBriefcase,
  IconChevronRight,
  IconLock,
  IconMail,
  IconUser,
} from "@/components/icons";
import { PrivacyDialog } from "@/components/layout/PrivacyDialog";
import { useRegisterForm } from "@/lib/auth/useRegisterForm";

export function RegisterView() {
  const form = useRegisterForm();
  return (
    <div className="w-full max-w-[900px]">
      <AuthBrandBar />
        <div className="overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest lg:grid lg:grid-cols-2">
          <div className="relative hidden flex-col justify-center bg-primary px-10 py-12 text-on-primary [clip-path:polygon(0_0,100%_0,91%_100%,0_100%)] lg:flex">
            <h2 className="font-serif text-[34px] font-bold uppercase leading-[38px] tracking-[-0.5px]">
              Selamat Datang Kembali!
            </h2>
            <p className="mt-3 max-w-[270px] text-[13px] leading-[21px] text-on-primary-container">
              Sudah terdaftar sebagai Pengusul atau Peninjau? Silakan masuk
              dengan akun institusi Anda.
            </p>
            <Link
              className="mt-6 inline-flex items-center gap-2 self-start rounded-full border border-on-primary/80 px-5 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
              href="/login"
            >
              Masuk
              <IconArrowRight className="size-4" />
            </Link>
          </div>
          <div className="flex flex-col justify-center px-6 py-7 sm:px-8 lg:px-8">
            <h1 className="font-serif text-[28px] font-bold leading-[34px] tracking-[-0.25px] text-on-surface">
              Buat Akun
            </h1>
            <form className="mt-5 space-y-4" noValidate onSubmit={form.submit}>
              {form.formError ? (
                <AuthAlert tone="error">{form.formError}</AuthAlert>
              ) : null}
              <UnderlineField
                autoComplete="name"
                error={form.errors.fullName}
                icon={<IconUser className="size-4" />}
                id="register-name"
                label="Nama lengkap dan gelar"
                onChange={form.setFullName}
                placeholder="Nama Lengkap & Gelar"
                value={form.fullName}
              />
              <UnderlineField
                autoComplete="email"
                error={form.errors.email}
                icon={<IconMail className="size-4" />}
                id="register-email"
                label="Email institusi"
                onChange={form.setEmail}
                placeholder="Email Institusi"
                type="email"
                value={form.email}
              />
              <div>
                <label className="sr-only" htmlFor="register-role">Peran</label>
                <div className="relative flex items-center border-b border-outline-variant pb-2 focus-within:border-primary">
                  <IconBriefcase className="pointer-events-none absolute left-0 top-1/2 size-4 -translate-y-1/2 text-on-surface-variant" />
                  <select
                    className="w-full appearance-none border-0 bg-transparent py-1 pl-7 pr-7 text-body-md text-on-surface focus:outline-none"
                    defaultValue="pengusul"
                    id="register-role"
                  >
                    <option value="pengusul">
                      Peran: Pengusul (Peneliti / Dosen)
                    </option>
                  </select>
                  <IconChevronRight className="pointer-events-none absolute right-0 top-1/2 size-4 -translate-y-1/2 rotate-90 text-on-surface-variant" />
                </div>
              </div>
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
