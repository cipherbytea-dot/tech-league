"use client";

import { useEffect, useRef } from "react";

import { IconDocument } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import { deadlineTone } from "@/lib/tracking/format";

import type { SharedProjectPayload } from "@/lib/api/types";

const DEADLINE_CLASSES = {
  neutral: "text-on-surface-variant",
  warning: "text-warning",
  error: "text-error",
} as const;

const SEVERITY_TONE: Record<"penggugur" | "catatan", "success" | "warning" | "error"> = {
  penggugur: "error",
  catatan: "warning",
};

const CONFIDENCE_LABEL: Record<string, string> = {
  pasti: "Pasti",
  perkiraan: "Perkiraan",
  model: "Model",
};

const REF_STATUS_LABEL: Record<string, { label: string; tone: "neutral" | "primary" | "success" | "warning" | "error" }> = {
  verified: { label: "Terverifikasi", tone: "success" },
  review: { label: "Perlu Tinjau", tone: "warning" },
  problem: { label: "Bermasalah", tone: "error" },
};

interface SharedProjectViewProps {
  data: SharedProjectPayload;
  token: string;
}

export function SharedProjectView({ data, token: _token }: SharedProjectViewProps) {
  const qrRef = useRef<HTMLCanvasElement>(null);
  const url = typeof window !== "undefined" ? window.location.href : "";

  useEffect(() => {
    const canvas = qrRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const size = 160;
    canvas.width = size;
    canvas.height = size;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, size, size);
    ctx.fillStyle = "#000000";
    const img = new Image();
    img.onload = () => {
      ctx.drawImage(img, 0, 0, size, size);
    };
    img.onerror = () => {
      // fallback: draw a simple pattern
      ctx.fillStyle = "#000000";
      for (let x = 0; x < size; x += 8) {
        for (let y = 0; y < size; y += 8) {
          if ((x + y) % 16 === 0) ctx.fillRect(x, y, 4, 4);
        }
      }
    };
    img.src = `https://api.qrserver.com/v1/create-qr-code/?size=${size}x${size}&data=${encodeURIComponent(url)}`;
  }, [url]);

  const { project, readiness, findings, references, disclaimer } = data;
  const tone = deadlineTone(0);

  return (
    <div className="mx-auto w-full max-w-[720px] px-page-margin py-gutter-xl">
      <header className="mb-gutter-lg">
        <p className="font-mono text-mono-sm text-on-surface-variant">Pratinjau Baca-Saja</p>
        <h1 className="mt-2 font-serif text-display-lg text-on-surface">{project.title}</h1>
        <div className="mt-3 flex flex-wrap items-center gap-4 text-body-sm text-on-surface-variant">
          <span>{project.scheme_name}</span>
          <span className={DEADLINE_CLASSES[tone]}>📅 {project.deadline_label}</span>
        </div>
      </header>

      <section className="card-surface p-gutter-md mb-gutter-lg">
        <h2 className="font-serif text-headline-sm text-on-surface">Kesiapan Pemeriksaan</h2>
        <div className="mt-3 grid gap-4 sm:grid-cols-3">
          <div className="rounded-md border border-outline-variant bg-surface-container-low p-4">
            <p className="text-label-sm text-on-surface-variant">Penggugur</p>
            <p className="mt-1 font-mono text-3xl text-error tabular-nums">{readiness.penggugur_open}</p>
          </div>
          <div className="rounded-md border border-outline-variant bg-surface-container-low p-4">
            <p className="text-label-sm text-on-surface-variant">Catatan</p>
            <p className="mt-1 font-mono text-3xl text-warning tabular-nums">{readiness.catatan_open}</p>
          </div>
          <div className="rounded-md border border-outline-variant bg-surface-container-low p-4">
            <p className="text-label-sm text-on-surface-variant">Skor</p>
            <p className="mt-1 font-mono text-3xl text-on-surface tabular-nums">
              {readiness.readiness_score ?? "—"}
            </p>
          </div>
        </div>
      </section>

      {findings.length > 0 && (
        <section className="mb-gutter-lg">
          <h2 className="font-serif text-headline-sm text-on-surface">Temuan ({findings.length})</h2>
          <div className="mt-3 space-y-3">
            {findings.map((finding) => (
              <article
                key={finding.code}
                className="card-surface p-gutter-md"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-serif text-title-md text-on-surface">{finding.title}</h3>
                      <StatusBadge tone={SEVERITY_TONE[finding.severity]}>
                        {finding.severity === "penggugur" ? "Penggugur" : "Catatan"}
                      </StatusBadge>
                      <StatusBadge tone="neutral">{CONFIDENCE_LABEL[finding.confidence]}</StatusBadge>
                    </div>
                    <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
                      Kode: {finding.code}
                    </p>
                    <p className="mt-1 font-mono text-mono-sm text-on-surface-variant">
                      Bukti: Halaman panduan {finding.evidence.guide_page ?? "—"} · Halaman draf {finding.evidence.draft_page ?? "—"}
                    </p>
                    <StatusBadge tone="neutral">{finding.status}</StatusBadge>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {references.length > 0 && (
        <section className="mb-gutter-lg">
          <h2 className="font-serif text-headline-sm text-on-surface">Daftar Pustaka ({references.length})</h2>
          <div className="mt-3 space-y-3">
            {references.map((ref, idx) => {
              const st = (REF_STATUS_LABEL as Record<string, { label: string; tone: "neutral" | "primary" | "success" | "warning" | "error" }>)[ref.status] ?? { label: ref.status, tone: "neutral" as const };
              return (
                <article
                  key={`${ref.title}-${idx}`}
                  className="card-surface p-gutter-md"
                >
                  <p className="font-medium text-body-md text-on-surface">{ref.title}</p>
                  <p className="mt-1 text-body-sm text-on-surface-variant">
                    {ref.authors} ({ref.year})
                  </p>
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <StatusBadge tone={st.tone}>{st.label}</StatusBadge>
                    {ref.verified_via && (
                      <span className="font-mono text-mono-sm text-on-surface-variant">
                        via {ref.verified_via}
                      </span>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        </section>
      )}

      <section className="card-surface p-gutter-md mb-gutter-lg border-border-variant">
        <h2 className="font-serif text-headline-sm text-on-surface">Bagikan</h2>
        <div className="mt-3 flex flex-col sm:flex-row items-center gap-4">
          <canvas
            ref={qrRef}
            className="rounded-md bg-white shrink-0"
            width={160}
            height={160}
            aria-label="QR code tautan baca-saja"
          />
          <div className="min-w-0 flex-1 space-y-2">
            <label className="block text-label-sm text-on-surface-variant">URL tautan</label>
            <div className="flex items-center gap-2">
              <input
                readOnly
                value={url}
                className="flex-1 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2 font-mono text-mono-sm text-on-surface"
              />
              <button
                className="inline-flex items-center justify-center gap-2 rounded-full border border-outline-variant bg-surface-container-lowest px-4 py-2 text-label-sm text-on-surface transition-colors hover:bg-surface-container-low"
                onClick={() => navigator.clipboard.writeText(url)}
                type="button"
              >
                <IconDocument className="size-4" /> Salin
              </button>
            </div>
          </div>
        </div>
      </section>

      <p className="text-center text-body-sm text-on-surface-variant">{disclaimer}</p>
    </div>
  );
}
