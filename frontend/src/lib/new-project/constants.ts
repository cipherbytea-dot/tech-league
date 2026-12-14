import type { CitationStyle } from "@/lib/api/types";

export const MAX_UPLOAD_MB = 10;
export const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024;
export const MAX_TITLE_CHARS = 200;
export const MAX_GOAL_CHARS = 1000;
export const DRAFT_VERSION_LABEL = "v1";
export const ACCEPTED_UPLOAD_EXTENSIONS: readonly string[] = [".docx", ".pdf"];
export const ACCEPTED_UPLOAD_TYPES = ".docx,.pdf";

export const CITATION_STYLE_OPTIONS: { value: CitationStyle; label: string }[] =
  [
    { label: "APA Edisi ke-7", value: "apa" },
    { label: "IEEE", value: "ieee" },
    { label: "Deteksi otomatis", value: "auto" },
  ];
