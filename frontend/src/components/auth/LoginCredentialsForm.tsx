"use client";

import { UnderlineField, UnderlinePasswordField } from "@/components/auth/UnderlineField";
import { AUTH_PRIMARY_BUTTON } from "@/components/auth/authStyles";
import { IconLock, IconUser } from "@/components/icons";
import type { LoginFormState } from "@/lib/auth/useLoginForm";

interface LoginCredentialsFormProps {
  form: LoginFormState;
}

export function LoginCredentialsForm({ form }: LoginCredentialsFormProps) {
  const locked = form.submitting || form.cooldown > 0;

  return (
    <form className="mt-5 space-y-5" noValidate onSubmit={form.submit}>
      {form.formError ? (
        <p
          className="rounded-md border border-error-container bg-error-container/50 p-3 text-body-sm text-on-error-container"
          role="alert"
        >
          {form.formError}
          {form.cooldown > 0 ? (
            <span className="mt-1 block font-mono text-mono-sm tabular-nums">
              Coba lagi dalam {form.cooldown} detik.
            </span>
          ) : null}
        </p>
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
      <button className={AUTH_PRIMARY_BUTTON} disabled={locked} type="submit">
        {form.cooldown > 0
          ? `Coba lagi (${form.cooldown} detik)`
          : form.submitting
            ? "Memproses…"
            : "Masuk"}
      </button>
    </form>
  );
}
