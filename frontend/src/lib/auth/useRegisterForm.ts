"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { register } from "@/lib/api/auth";
import { readRegisteredAccounts, saveRegisteredAccount } from "@/lib/auth/demoAccounts";
import { describeAuthError } from "@/lib/auth/errors";
import { APP_HOME_PATH } from "@/lib/auth/guards";
import {
  type RegisterErrors,
  passwordStrength,
  validateRegister,
} from "@/lib/auth/validation";

export interface RegisterFormState {
  fullName: string;
  email: string;
  password: string;
  consent: boolean;
  errors: RegisterErrors;
  formError: string | null;
  submitting: boolean;
  passwordStrength: number;
  setFullName: (value: string) => void;
  setEmail: (value: string) => void;
  setPassword: (value: string) => void;
  setConsent: (value: boolean) => void;
  submit: (event: React.FormEvent<HTMLFormElement>) => Promise<void>;
}

function clear<K extends keyof RegisterErrors>(
  errors: RegisterErrors,
  key: K,
): RegisterErrors {
  return { ...errors, [key]: undefined };
}

export function useRegisterForm(): RegisterFormState {
  const router = useRouter();
  const [fullName, setFullNameValue] = useState("");
  const [email, setEmailValue] = useState("");
  const [password, setPasswordValue] = useState("");
  const [consent, setConsentValue] = useState(false);
  const [errors, setErrors] = useState<RegisterErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [passwordStrengthValue, setPasswordStrengthValue] = useState(0);

  function setFullName(value: string) {
    setFullNameValue(value);
    setErrors((current) => clear(current, "fullName"));
  }

  function setEmail(value: string) {
    setEmailValue(value);
    setErrors((current) => clear(current, "email"));
  }

  function setPassword(value: string) {
    setPasswordValue(value);
    setPasswordStrengthValue(passwordStrength(value));
    setErrors((current) => clear(current, "password"));
  }

  function setConsent(value: boolean) {
    setConsentValue(value);
    setErrors((current) => clear(current, "consent"));
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const validation = validateRegister({
      consent,
      email,
      fullName,
      password,
    });
    setErrors(validation.errors);
    if (!validation.valid) {
      return;
    }
    setSubmitting(true);
    setFormError(null);
    const taken = readRegisteredAccounts().some(
      (account) => account.label.trim().toLowerCase() === fullName.trim().toLowerCase(),
    );
    if (taken) {
      setSubmitting(false);
      setErrors((current) => ({
        ...current,
        fullName: "Nama pengguna sudah digunakan. Gunakan nama lain.",
      }));
      return;
    }
    try {
      await register({
        email,
        full_name: fullName,
        password,
      });
      // Simpan hanya di peramban penguji agar akun baru muncul di "Set Akun".
      // Kata sandi tidak disimpan; pengguna mengetiknya sendiri saat masuk.
      saveRegisteredAccount({
        email,
        label: fullName,
      });
      router.replace(APP_HOME_PATH);
      router.refresh();
    } catch (error) {
      setFormError(
        describeAuthError(error, "Pendaftaran gagal. Periksa koneksi lalu coba lagi."),
      );
    } finally {
      setSubmitting(false);
    }
  }

  return {
    consent,
    email,
    errors,
    formError,
    fullName,
    password,
    passwordStrength: passwordStrengthValue,
    setConsent,
    setEmail,
    setFullName,
    setPassword,
    submit,
    submitting,
  };
}
