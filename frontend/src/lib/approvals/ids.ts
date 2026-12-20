/** Membuat kunci idempotensi unik untuk aksi persetujuan yang bersifat permanen. */
export function newIdempotencyKey(scope: string): string {
  const uuid = globalThis.crypto.randomUUID();
  return `telisik-${scope}-${uuid}`.slice(0, 128);
}
