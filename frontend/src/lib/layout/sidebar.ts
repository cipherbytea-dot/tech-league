export const SIDEBAR_STORAGE_KEY = "telisik.sidebar.collapsed";

type StorageLike = {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
};

/** Membaca pilihan pengguna; nilai tak dikenal kembali ke keadaan terbuka. */
export function readSidebarCollapsed(storage: StorageLike | null): boolean {
  if (!storage) {
    return false;
  }
  return storage.getItem(SIDEBAR_STORAGE_KEY) === "1";
}

export function writeSidebarCollapsed(
  storage: StorageLike | null,
  collapsed: boolean,
): void {
  if (!storage) {
    return;
  }
  storage.setItem(SIDEBAR_STORAGE_KEY, collapsed ? "1" : "0");
}

/**
 * Dua huruf awal untuk ruang sempit. Gelar seperti "Dr." dilewati agar
 * inisial mewakili nama orang, bukan titel.
 */
export function initialsOf(fullName: string | null, fallback = "P"): string {
  if (!fullName) {
    return fallback;
  }

  const words = fullName
    .split(/\s+/)
    .map((word) => word.replace(/[^\p{L}]/gu, ""))
    .filter((word) => word.length > 0 && !/^(dr|drs|prof|ir|s\.?t|m\.?m)$/i.test(word));

  if (words.length === 0) {
    return fallback;
  }

  if (words.length === 1) {
    return words[0]?.slice(0, 2).toUpperCase() ?? fallback;
  }
  return words
    .slice(-2)
    .map((word) => word.charAt(0))
    .join("")
    .toUpperCase();
}
