"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { AuthAlert, BoxedField } from "@/components/auth/AuthAlert";
import { RecoveryLayout } from "@/components/auth/RecoveryLayout";
import { AUTH_LINK, AUTH_PRIMARY_BUTTON } from "@/components/auth/authStyles";
import { IconArrowLeft, IconArrowRight } from "@/components/icons";
import { confirmPasswordReset } from "@/lib/api/auth";
import { describeAuthError } from "@/lib/auth/errors";
import {
  type ResetConfirmErrors,
  validateResetConfirm,
} from "@/lib/auth/validation";

interface ResetPasswordViewProps {
  token: string | null;
}

export function ResetPasswordView({ token }: ResetPasswordViewProps) {
  const router = useRouter();
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [errors, setErrors] = useState<ResetConfirmErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) {
      setFormError("Tautan pemulihan tidak valid. Minta tautan baru.");
      return;
    }
    const validation = validateResetConfirm({ newPassword, confirmPassword });
    setErrors(validation.errors);
    if (!validation.valid) {
      return;
    }
    setSubmitting(true);
    setFormError(null);
    try {
      await confirmPasswordReset({ new_password: newPassword, token });
      router.replace("/login?reset=1");
      router.refresh();
    } catch (error) {
      setFormError(
        describeAuthError(error, "Kata sandi gagal diubah. Periksa koneksi lalu coba lagi."),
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
        Atur Ulang Kata Sandi
      </h1>
      <p className="mt-1 text-[13px] leading-[19px] text-on-surface-variant">
        Masukkan kata sandi baru untuk akun institusi Anda. Tautan ini hanya
        dapat digunakan satu kali.
      </p>
      {!token ? (
        <div className="mt-5 space-y-4">
          <AuthAlert tone="error">
            Tautan pemulihan tidak valid atau sudah kedaluwarsa. Minta tautan baru.
          </AuthAlert>
          <Link className={AUTH_LINK} href="/lupa-sandi">
            Minta tautan pemulihan baru
          </Link>
        </div>
      ) : (
        <form className="mt-5 space-y-4" noValidate onSubmit={submit}>
          {formError ? <AuthAlert tone="error">{formError}</AuthAlert> : null}
          <BoxedField
            autoComplete="new-password"
            error={errors.newPassword}
            id="reset-password"
            label="Kata Sandi Baru"
            onChange={(value) => {
              setNewPassword(value);
              setErrors((current) => ({ ...current, newPassword: undefined }));
            }}
            placeholder="Minimal 8 karakter"
            type="password"
            value={newPassword}
          />
          <BoxedField
            autoComplete="new-password"
            error={errors.confirmPassword}
            id="reset-confirm"
            label="Ulangi Kata Sandi Baru"
            onChange={(value) => {
              setConfirmPassword(value);
              setErrors((current) => ({ ...current, confirmPassword: undefined }));
            }}
            placeholder="Ulangi kata sandi baru"
            type="password"
            value={confirmPassword}
          />
          <button className={AUTH_PRIMARY_BUTTON} disabled={submitting} type="submit">
            {submitting ? "Menyimpan…" : "Atur Ulang Kata Sandi"}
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
