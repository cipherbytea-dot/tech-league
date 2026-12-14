import { apiFetch } from "@/lib/api/client";
import type { UploadDocumentInput, UploadedDocument } from "@/lib/api/types";

/**
 * Mengunggah satu berkas dokumen proyek. `Content-Type` dibiarkan diisi
 * peramban agar boundary multipart benar; `Idempotency-Key` mencegah
 * unggahan ganda saat percobaan ulang.
 */
export function uploadDocument(
  projectId: string,
  input: UploadDocumentInput,
): Promise<UploadedDocument> {
  const form = new FormData();
  form.set("file", input.file, input.file.name);
  form.set("kind", input.kind);
  if (input.versionLabel) {
    form.set("version_label", input.versionLabel);
  }
  if (input.note) {
    form.set("note", input.note);
  }

  return apiFetch<UploadedDocument>(`/projects/${projectId}/documents`, {
    body: form,
    headers: { "Idempotency-Key": input.idempotencyKey },
    method: "POST",
  });
}
