import type { ReactNode } from "react";

interface BoxedFieldProps {
  id: string;
  label: string;
  type?: string;
  value: string;
  placeholder?: string;
  autoComplete?: string;
  error?: string;
  onChange: (value: string) => void;
}

export function BoxedField({
  id,
  label,
  type = "text",
  value,
  placeholder,
  autoComplete,
  error,
  onChange,
}: BoxedFieldProps) {
  return (
    <div>
      <label
        className="block text-label-md text-on-surface"
        htmlFor={id}
      >
        {label}
      </label>
      <input
        aria-describedby={error ? `${id}-error` : undefined}
        aria-invalid={Boolean(error)}
        autoComplete={autoComplete}
        className={[
          "mt-1.5 w-full rounded-md border bg-surface-container-lowest px-3 py-2 text-body-md text-on-surface placeholder:text-on-surface-variant/70 focus:border-primary focus:outline-none",
          error ? "border-error focus:border-error" : "border-outline",
        ].join(" ")}
        id={id}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        type={type}
        value={value}
      />
      {error ? (
        <p className="mt-1 text-body-sm text-error" id={`${id}-error`} role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export function AuthAlert({
  tone,
  children,
}: {
  tone: "error" | "success" | "info";
  children: ReactNode;
}) {
  const toneClass =
    tone === "error"
      ? "border-error-container bg-error-container/50 text-on-error-container"
      : tone === "success"
        ? "border-success bg-success-container text-on-success-container"
        : "border-outline-variant bg-surface-container-low text-on-surface-variant";
  return (
    <div
      className={`rounded-md border p-3 text-body-sm ${toneClass}`}
      role={tone === "error" ? "alert" : "status"}
    >
      {children}
    </div>
  );
}
