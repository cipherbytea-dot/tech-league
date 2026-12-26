"use client";

import { useState } from "react";

import { IconEye, IconEyeOff } from "@/components/icons";

interface UnderlineFieldProps {
  id: string;
  label: string;
  icon: React.ReactNode;
  type?: string;
  value: string;
  placeholder?: string;
  autoComplete?: string;
  error?: string;
  onChange: (value: string) => void;
  trailing?: React.ReactNode;
}

const FIELD_WRAPPER =
  "relative flex items-center border-b border-outline-variant pb-2 focus-within:border-primary";
const FIELD_INPUT =
  "w-full border-0 bg-transparent py-1 pl-7 pr-1 text-body-md text-on-surface placeholder:text-on-surface-variant focus:outline-none";
const FIELD_ICON =
  "pointer-events-none absolute left-0 top-1/2 size-4 -translate-y-1/2 text-on-surface-variant";

export function UnderlineField({
  id,
  label,
  icon,
  type = "text",
  value,
  placeholder,
  autoComplete,
  error,
  onChange,
  trailing,
}: UnderlineFieldProps) {
  return (
    <div>
      <label className="sr-only" htmlFor={id}>
        {label}
      </label>
      <div className={FIELD_WRAPPER}>
        <span className={FIELD_ICON}>{icon}</span>
        <input
          aria-describedby={error ? `${id}-error` : undefined}
          aria-invalid={Boolean(error)}
          autoComplete={autoComplete}
          className={FIELD_INPUT}
          id={id}
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          type={type}
          value={value}
        />
        {trailing}
      </div>
      {error ? (
        <p className="mt-1 text-body-sm text-error" id={`${id}-error`} role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}

interface UnderlinePasswordFieldProps
  extends Omit<UnderlineFieldProps, "type" | "trailing"> {
  icon: React.ReactNode;
}

export function UnderlinePasswordField({
  icon,
  ...props
}: UnderlinePasswordFieldProps) {
  const [visible, setVisible] = useState(false);
  return (
    <UnderlineField
      {...props}
      icon={icon}
      trailing={
        <button
          aria-label={visible ? "Sembunyikan kata sandi" : "Tampilkan kata sandi"}
          className="flex size-6 shrink-0 items-center justify-center rounded text-on-surface-variant transition-colors duration-100 ease-out hover:text-primary"
          onClick={() => setVisible((current) => !current)}
          type="button"
        >
          {visible ? (
            <IconEyeOff className="size-[18px]" />
          ) : (
            <IconEye className="size-[18px]" />
          )}
        </button>
      }
      type={visible ? "text" : "password"}
    />
  );
}
