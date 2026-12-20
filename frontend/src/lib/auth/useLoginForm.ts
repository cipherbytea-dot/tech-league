"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { login } from "@/lib/api/auth";
import { describeAuthError, rateLimitSeconds } from "@/lib/auth/errors";
import { safeNextPath } from "@/lib/auth/guards";
import { useRateLimitCountdown } from "@/lib/auth/useRateLimitCountdown";
import {
  type LoginErrors,
  validateLogin,
} from "@/lib/auth/validation";

export interface LoginFormState {
  email: string;
  password: string;
  errors: LoginErrors;
  formError: string | null;
  submitting: boolean;
  cooldown: number;
  setEmail: (value: string) => void;
  setPassword: (value: string) => void;
  setCredentials: (email: string, password: string) => void;
  submit: (event: React.FormEvent<HTMLFormElement>) => Promise<void>;
}

export function useLoginForm(next: string | null): LoginFormState {
  const router = useRouter();
  const [email, setEmailValue] = useState("");
  const [password, setPasswordValue] = useState("");
  const [errors, setErrors] = useState<LoginErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const countdown = useRateLimitCountdown();

  function setEmail(value: string) {
    setEmailValue(value);
    setErrors((current) => ({ ...current, email: undefined }));
  }

  function setPassword(value: string) {
    setPasswordValue(value);
    setErrors((current) => ({ ...current, password: undefined }));
  }

  function setCredentials(nextEmail: string, nextPassword: string) {
    setEmailValue(nextEmail);
    setPasswordValue(nextPassword);
    setErrors({});
    setFormError(null);
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const validation = validateLogin({ email, password });
    setErrors(validation.errors);
    if (!validation.valid) {
      return;
    }
    setSubmitting(true);
    setFormError(null);
    try {
      await login({ email, password });
      router.replace(safeNextPath(next));
      router.refresh();
    } catch (error) {
      const wait = rateLimitSeconds(error);
      if (wait > 0) {
        countdown.start(wait);
      }
      setFormError(describeAuthError(error, "Gagal masuk. Periksa koneksi lalu coba lagi."));
    } finally {
      setSubmitting(false);
    }
  }

  return {
    cooldown: countdown.seconds,
    email,
    errors,
    formError,
    password,
    setCredentials,
    setEmail,
    setPassword,
    submit,
    submitting,
  };
}
