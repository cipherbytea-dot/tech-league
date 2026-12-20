import { cookies } from "next/headers";

import { ACCESS_TOKEN_KEY } from "@/lib/auth/token";

/** Sesi valid dari cookie yang ditulis middleware (tersedia di Server Component).
 * Data demo hanya boleh ditampilkan bila tidak ada sesi login yang valid.
 */
export async function hasValidServerSession(): Promise<boolean> {
  const cookieStore = await cookies();
  return Boolean(cookieStore.get(ACCESS_TOKEN_KEY)?.value);
}
