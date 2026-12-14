"use client";

import { useRef } from "react";
import type { ChangeEvent } from "react";

import { IconDocument } from "@/components/icons";

interface FileFieldProps {
  id: string;
  label: string;
  description: string;
  accept: string;
  badge?: string;
  badgeTone?: "success" | "neutral";
  fileName: string | null;
  fileSize: number | null;
  error?: string;
  onSelect: (file: File | null) => void;
}

function formatSize(bytes: number): string {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
  }
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export function FileField({
  id,
  label,
  description,
  accept,
  badge,
  badgeTone = "success",
  fileName,
  fileSize,
  error,
  onSelect,
}: FileFieldProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  const badgeClass =
    badgeTone === "success"
      ? "border-success bg-success-container text-on-success-container"
      : "border-outline-variant bg-surface-container text-on-surface-variant";

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    onSelect(file);
    event.target.value = "";
  }

  return (
    <div
      className={[
        "flex flex-col rounded-md border border-dashed p-gutter-md",
        fileName
          ? "border-outline bg-surface-container-low"
          : "border-outline-variant bg-surface-container-lowest",
        error ? "border-error" : "",
      ].join(" ")}
    >
      <div className="flex items-start justify-between gap-gutter-sm">
        <div>
          <label className="text-label-lg text-on-surface" htmlFor={id}>
            {label}
          </label>
          <p className="mt-1 text-body-sm text-on-surface-variant">
            {description}
          </p>
        </div>
        {badge ? (
          <span
            className={`shrink-0 rounded-sm border px-2 py-0.5 text-label-sm ${badgeClass}`}
          >
            {badge}
          </span>
        ) : null}
      </div>

      <div className="mt-gutter-lg flex items-center justify-between gap-gutter-sm">
        <span className="flex min-w-0 items-center gap-2 font-mono text-mono-sm text-on-surface-variant">
          <IconDocument className="size-4 shrink-0" />
          <span className="truncate">
            {fileName ?? "Belum ada berkas"}
            {fileName && fileSize !== null ? ` · ${formatSize(fileSize)}` : ""}
          </span>
        </span>
        <button
          className="shrink-0 rounded-md border border-outline px-3 py-1.5 text-label-md text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container"
          onClick={() => inputRef.current?.click()}
          type="button"
        >
          {fileName ? "Ganti" : "Pilih File"}
        </button>
      </div>

      <input
        accept={accept}
        className="sr-only"
        id={id}
        onChange={handleChange}
        ref={inputRef}
        type="file"
      />
      {error ? <p className="mt-gutter-sm text-body-sm text-error">{error}</p> : null}
    </div>
  );
}
