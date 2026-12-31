"use client";

import { useEffect, type ReactNode } from "react";

import { IconClose } from "@/components/icons";

interface ApprovalModalProps {
  titleId: string;
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: ReactNode;
  footer: ReactNode;
  maxWidthClass?: string;
}

export function ApprovalModal({
  titleId,
  title,
  subtitle,
  onClose,
  children,
  footer,
  maxWidthClass = "max-w-xl",
}: ApprovalModalProps) {
  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-gutter-md">
      <button
        aria-label="Tutup dialog"
        className="animate-backdrop-fade absolute inset-0 bg-on-background/40"
        onClick={onClose}
        type="button"
      />
      <div
        aria-labelledby={titleId}
        aria-modal="true"
        className={`animate-dialog-in relative max-h-[90vh] w-full overflow-y-auto rounded-lg border border-outline-variant bg-surface-container-lowest ${maxWidthClass}`}
        role="dialog"
      >
        <div className="flex items-start justify-between gap-gutter-md border-b border-outline-variant px-gutter-lg py-gutter-md">
          <div className="min-w-0">
            <h2 className="font-serif text-title-lg text-on-surface" id={titleId}>
              {title}
            </h2>
            {subtitle ? (
              <p className="mt-1 text-body-sm text-on-surface-variant">
                {subtitle}
              </p>
            ) : null}
          </div>
          <button
            aria-label="Tutup dialog"
            className="rounded-sm border border-outline-variant p-1 text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
            onClick={onClose}
            type="button"
          >
            <IconClose className="size-4" />
          </button>
        </div>
        <div className="space-y-gutter-md px-gutter-lg py-gutter-md">
          {children}
        </div>
        <div className="flex flex-col-reverse gap-gutter-sm border-t border-outline-variant bg-surface-container-low px-gutter-lg py-gutter-md sm:flex-row sm:justify-end">
          {footer}
        </div>
      </div>
    </div>
  );
}
