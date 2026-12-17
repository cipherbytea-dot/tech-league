import type { Role } from "@/lib/api/types";

export function parseHistoryRole(value: string | string[] | undefined): Role {
  return value === "peninjau" ? "peninjau" : "pengusul";
}
