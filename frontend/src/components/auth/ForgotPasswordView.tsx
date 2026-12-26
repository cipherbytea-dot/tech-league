"use client";

import Link from "next/link";
import { useState } from "react";

import { AuthAlert, BoxedField } from "@/components/auth/AuthAlert";
import { RecoveryLayout } from "@/components/auth/RecoveryLayout";
import { AUTH_LINK, AUTH_PRIMARY_BUTTON } from "@/components/auth/authStyles";
import { IconArrowLeft, IconArrowRight } from "@/components/icons";
import { requestPasswordReset } from "@/lib/api/auth";
import { describeAuthError } from "@/lib/auth/errors";
import {
  type ResetRequestErrors,
  validateResetRequest,
} from "@/lib/auth/validation";

export function ForgotPasswordView() {
  const [email, setEmail] = useState("");
  const [errors, setErrors] = useState<ResetRequestErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [sent, setSent] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const validation = validateResetRequest({ email });
    setErrors(validation.errors);
    if (!validation.valid) {
      return;
    }
    setSubmitting(true);
    setFormError(null);
    try {
      await requestPasswordReset({ email });
      setSent(true);
    } catch (error) {
      setFormError(
        describeAuthError(error, "Permintaan pemulihan gagal. Periksa koneksi lalu coba lagi."),
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <RecoveryLayout>
      <Link
        className="inline-flex min-h-6 items-center gap-1.5 self-start text-[11px] font-bold leading-4 text-primary hover:text-primary-container"
        href="/login"
      >
        <IconArrowLeft className="size-3.5" />
        Kembali ke Masuk
      </Link>
      <h1 className="mt-6 font-serif text-[28px] font-bold leading-[34px] tracking-[-0.25px] text-on-surface">
        Lupa Kata Sandi?
      </h1>
      <p className="mt-1 text-[13px] leading-[19px] text-on-surface-variant">
        Masukkan alamat email institusi yang terdaftar. Kami akan mengirimkan
        tautan untuk mengatur ulang kata sandi Anda.
      </p>
      {sent ? (
        <div className="mt-5 space-y-4">
          <AuthAlert tone="success">
            Jika surel terdaftar, tautan pemulihan telah dikirim. Periksa kotak
            masuk Anda; tautan berlaku 30 menit dan sekali pakai.
          </AuthAlert>
          <div className="flex flex-wrap gap-3">
            <Link className={AUTH_LINK} href="/login">Kembali ke Masuk</Link>
            <button
              className="text-body-sm text-on-surface-variant underline decoration-outline-variant underline-offset-2 hover:text-primary"
              onClick={() => setSent(false)}
              type="button"
            >
              Kirim ulang dengan email lain
            </button>
          </div>
        </div>
      ) : (
        <form className="mt-5 space-y-4" noValidate onSubmit={submit}>
          {formError ? <AuthAlert tone="error">{formError}</AuthAlert> : null}
          <BoxedField
            autoComplete="email"
            error={errors.email}
            id="forgot-email"
            label="Email Institusi"
            onChange={(value) => {
              setEmail(value);
              setErrors({});
            }}
            placeholder="rina.kusuma@kampus.ac.id"
            type="email"
            value={email}
          />
          <button className={AUTH_PRIMARY_BUTTON} disabled={submitting} type="submit">
            {submitting ? "Mengirim…" : "Kirim Tautan Pemulihan"}
            {submitting ? null : <IconArrowRight className="size-4" />}
          </button>
        </form>
      )}
      <div className="mt-5 border-t border-outline-variant pt-4">
        <p className="text-[11px] leading-[17px] text-on-surface-variant">
          Alat bantu awal, bukan keputusan resmi pemberi proposal.
        </p>
      </div>
    </RecoveryLayout>
  );
}
