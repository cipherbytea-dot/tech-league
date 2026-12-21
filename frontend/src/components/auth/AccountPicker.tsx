"use client";

import { IconChevronRight, IconTrash, IconUser } from "@/components/icons";
import type { LoginAccount } from "@/lib/auth/demoAccounts";

interface AccountPickerProps {
  demo: LoginAccount[];
  registered: LoginAccount[];
  onPick: (account: LoginAccount) => void;
  onRemove: (email: string) => void;
  onClose: () => void;
}

const PANEL_CLASS =
  "mt-3 rounded-md border border-outline-variant bg-surface-container-low p-3 text-left";

export function AccountPicker({
  demo,
  registered,
  onPick,
  onRemove,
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
          onRemove={onRemove}
          removable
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
  onRemove,
  removable = false,
}: {
  label: string;
  accounts: LoginAccount[];
  onPick: (account: LoginAccount) => void;
  onRemove?: (email: string) => void;
  removable?: boolean;
}) {
  return (
    <div className="mt-3">
      <p className="font-mono text-[11px] font-medium uppercase tracking-wide text-on-surface-variant">
        {label}
      </p>
      <ul className="mt-1.5 space-y-1.5">
        {accounts.map((account) => (
          <li key={account.email}>
            <div className="flex w-full items-center gap-2 rounded border border-outline-variant bg-surface-container-lowest px-2.5 py-2 text-left transition-colors duration-100 ease-out hover:border-primary">
              <button
                className="flex flex-1 items-center gap-2 text-left transition-colors hover:text-primary"
                onClick={() => onPick(account)}
                type="button"
              >
                <IconUser className="size-4 shrink-0 text-on-surface-variant" />
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-body-sm text-on-surface">
                    {account.label}
                  </span>
                  <span className="block truncate font-mono text-mono-sm text-on-surface-variant">
                    {account.email}
                  </span>
                </span>
                <IconChevronRight className="size-4 shrink-0 text-on-surface-variant" />
              </button>
              {removable && onRemove ? (
                <button
                  aria-label={`Hapus akun ${account.email}`}
                  className="rounded p-1 text-on-surface-variant transition-colors duration-100 ease-out hover:bg-error hover:text-on-error"
                  onClick={(event) => {
                    event.stopPropagation();
                    onRemove(account.email);
                  }}
                  type="button"
                >
                  <IconTrash className="size-4 shrink-0" />
                </button>
              ) : null}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
