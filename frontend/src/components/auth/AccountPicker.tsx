"use client";

import { IconChevronRight, IconUser } from "@/components/icons";
import type { DemoAccount } from "@/lib/auth/demoAccounts";

interface AccountPickerProps {
  demo: DemoAccount[];
  registered: DemoAccount[];
  onPick: (account: DemoAccount) => void;
  onClose: () => void;
}

const PANEL_CLASS =
  "mt-3 rounded-md border border-outline-variant bg-surface-container-low p-3 text-left";

export function AccountPicker({
  demo,
  registered,
  onPick,
  onClose,
}: AccountPickerProps) {
  const empty = demo.length === 0 && registered.length === 0;

  return (
    <div className={PANEL_CLASS} id="login-account-picker">
      <div className="flex items-center justify-between gap-3">
        <p className="text-label-md text-on-surface">Pilih akun untuk diisi otomatis</p>
        <button
          className="rounded px-2 py-1 text-label-sm text-on-surface-variant hover:text-primary"
          onClick={onClose}
          type="button"
        >
          Tutup
        </button>
      </div>

      {empty ? (
        <p className="mt-2 text-body-sm text-on-surface-variant">
          Belum ada akun tersimpan. Daftar akun baru atau isi email dan kata sandi
          secara manual.
        </p>
      ) : null}

      {registered.length > 0 ? (
        <AccountGroup
          accounts={registered}
          label="Akun terdaftar di peramban ini"
          onPick={onPick}
        />
      ) : null}
      {demo.length > 0 ? (
        <AccountGroup accounts={demo} label="Akun demo" onPick={onPick} />
      ) : null}
    </div>
  );
}

function AccountGroup({
  label,
  accounts,
  onPick,
}: {
  label: string;
  accounts: DemoAccount[];
  onPick: (account: DemoAccount) => void;
}) {
  return (
    <div className="mt-3">
      <p className="font-mono text-[11px] font-medium uppercase tracking-wide text-on-surface-variant">
        {label}
      </p>
      <ul className="mt-1.5 space-y-1.5">
        {accounts.map((account) => (
          <li key={account.email}>
            <button
              className="flex w-full items-center gap-2 rounded border border-outline-variant bg-surface-container-lowest px-2.5 py-2 text-left transition-colors duration-100 ease-out hover:border-primary"
              onClick={() => onPick(account)}
              type="button"
            >
              <IconUser className="size-4 shrink-0 text-on-surface-variant" />
              <span className="min-w-0 flex-1">
                <span className="block truncate text-body-sm text-on-surface">
                  {account.label}
                </span>
                <span className="block truncate font-mono text-mono-sm text-on-surface-variant">
                  {account.email} · {account.password}
                </span>
              </span>
              <IconChevronRight className="size-4 shrink-0 text-on-surface-variant" />
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
