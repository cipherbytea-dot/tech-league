/**
 * Akun demo dan akun terdaftar untuk tombol "Set Akun" di form masuk.
 *
 * Hanya untuk mempermudah pengujian lokal. Kata sandi akun demo dibaca dari
 * variabel lingkungan `NEXT_PUBLIC_DEMO_ACCOUNTS` (JSON) agar tidak ada
 * kredensial yang masuk ke repositori. Akun yang didaftarkan lewat form daftar
 * disimpan di localStorage peramban penguji.
 */

import type { TokenStorage } from "@/lib/auth/token";

export interface DemoAccount {
  email: string;
  password: string;
  label: string;
}

export const REGISTERED_ACCOUNTS_KEY = "telisik.registered_accounts";
const MAX_REGISTERED_ACCOUNTS = 20;

function defaultStorage(): TokenStorage | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage;
}

function normalizeEmail(email: string): string {
  return email.trim().toLowerCase();
}

function isAccount(value: unknown): value is Record<string, unknown> {
  if (!value || typeof value !== "object") {
    return false;
  }
  const record = value as Record<string, unknown>;
  return (
    typeof record.email === "string" &&
    record.email.trim().length > 0 &&
    typeof record.password === "string" &&
    record.password.length > 0
  );
}

function toAccount(value: Record<string, unknown>): DemoAccount {
  const email = normalizeEmail(String(value.email));
  return {
    email,
    password: String(value.password),
    label:
      typeof value.label === "string" && value.label.trim()
        ? value.label.trim()
        : email,
  };
}

/** Akun demo dari `NEXT_PUBLIC_DEMO_ACCOUNTS`; kosong bila tidak diatur. */
export function readDemoAccounts(): DemoAccount[] {
  const raw = process.env.NEXT_PUBLIC_DEMO_ACCOUNTS;
  if (!raw) {
    return [];
  }
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }
    return parsed.filter(isAccount).map(toAccount);
  } catch {
    return [];
  }
}

/** Akun yang didaftarkan lewat form daftar di peramban ini. */
export function readRegisteredAccounts(
  storage: TokenStorage | null = defaultStorage(),
): DemoAccount[] {
  if (!storage) {
    return [];
  }
  const raw = storage.getItem(REGISTERED_ACCOUNTS_KEY);
  if (!raw) {
    return [];
  }
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }
    return parsed.filter(isAccount).map(toAccount);
  } catch {
    return [];
  }
}

/** Simpan akun terdaftar; email yang sama diperbarui, bukan diduplikasi. */
export function saveRegisteredAccount(
  account: DemoAccount,
  storage: TokenStorage | null = defaultStorage(),
): void {
  if (!storage) {
    return;
  }
  const email = normalizeEmail(account.email);
  if (!email || !account.password) {
    return;
  }
  const next = readRegisteredAccounts(storage).filter(
    (item) => item.email !== email,
  );
  next.unshift({
    email,
    password: account.password,
    label: account.label.trim() || email,
  });
  storage.setItem(
    REGISTERED_ACCOUNTS_KEY,
    JSON.stringify(next.slice(0, MAX_REGISTERED_ACCOUNTS)),
  );
}

/** Hapus akun terdaftar dari localStorage. Tidak memengaruhi akun demo. */
export function removeRegisteredAccount(
  email: string,
  storage: TokenStorage | null = defaultStorage(),
): void {
  if (!storage) {
    return;
  }
  const normalized = normalizeEmail(email);
  const next = readRegisteredAccounts(storage).filter(
    (item) => item.email !== normalized,
  );
  storage.setItem(REGISTERED_ACCOUNTS_KEY, JSON.stringify(next));
}

/** Gabungan akun demo dan akun terdaftar untuk ditampilkan di form masuk. */
export function listLoginAccounts(
  storage: TokenStorage | null = defaultStorage(),
): { demo: DemoAccount[]; registered: DemoAccount[] } {
  const registered = readRegisteredAccounts(storage);
  const demo = readDemoAccounts().filter(
    (account) => !registered.some((item) => item.email === account.email),
  );
  return { demo, registered };
}
