import {
  REVISION_ACTION_OPTIONS,
  type RevisionFormState,
} from "@/lib/approvals/revision";

import { RevisionSelectField, RevisionTextField } from "./RevisionField";

interface RevisionActionFieldsProps {
  form: RevisionFormState;
  onChange: (form: RevisionFormState) => void;
}

const MARGIN_SIDE_OPTIONS = [
  { value: "left", label: "Kiri" },
  { value: "right", label: "Kanan" },
  { value: "top", label: "Atas" },
  { value: "bottom", label: "Bawah" },
] as const;

const CITATION_OPTIONS = [
  { value: "apa", label: "APA Edisi ke-7" },
  { value: "ieee", label: "IEEE" },
] as const;

export function RevisionActionFields({
  form,
  onChange,
}: RevisionActionFieldsProps) {
  return (
    <div className="space-y-3 rounded-md border border-outline-variant bg-surface-container-low p-3">
      <RevisionSelectField
        id="revision-action"
        label="Aksi revisi yang diizinkan"
        onChange={(value) =>
          onChange({
            ...form,
            action: value as RevisionFormState["action"],
          })
        }
        options={REVISION_ACTION_OPTIONS}
        value={form.action}
      />

      {form.action === "set_margin" ? (
        <div className="grid gap-3 sm:grid-cols-2">
          <RevisionSelectField
            id="revision-side"
            label="Sisi margin"
            onChange={(value) =>
              onChange({ ...form, side: value as RevisionFormState["side"] })
            }
            options={MARGIN_SIDE_OPTIONS}
            value={form.side}
          />
          <RevisionTextField
            id="revision-cm"
            label="Lebar margin (cm)"
            max={10}
            min={0}
            onChange={(value) => onChange({ ...form, cm: value })}
            step="0.01"
            type="number"
            value={form.cm}
          />
        </div>
      ) : null}

      {form.action === "set_font_family" ? (
        <RevisionTextField
          id="revision-family"
          label="Nama jenis huruf"
          onChange={(value) => onChange({ ...form, family: value })}
          value={form.family}
        />
      ) : null}

      {form.action === "set_font_size" ? (
        <RevisionTextField
          id="revision-pt"
          label="Ukuran huruf (pt)"
          max={24}
          min={6}
          onChange={(value) => onChange({ ...form, pt: value })}
          step="0.5"
          type="number"
          value={form.pt}
        />
      ) : null}

      {form.action === "set_line_spacing" ? (
        <RevisionTextField
          id="revision-spacing"
          label="Spasi baris (1,0–3,0)"
          max={3}
          min={1}
          onChange={(value) => onChange({ ...form, value })}
          step="0.05"
          type="number"
          value={form.value}
        />
      ) : null}

      {form.action === "normalize_citation_style" ? (
        <RevisionSelectField
          id="revision-style"
          label="Gaya sitasi"
          onChange={(value) =>
            onChange({ ...form, style: value as RevisionFormState["style"] })
          }
          options={CITATION_OPTIONS}
          value={form.style}
        />
      ) : null}
    </div>
  );
}
