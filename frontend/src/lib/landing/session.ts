import { APP_HOME_PATH } from "@/lib/auth/guards";

export interface LandingLink {
  href: string;
  label: string;
}

export const LANDING_LOGIN_HREF = "/login?next=%2Fberanda";
export const LANDING_SIGNUP_HREF = "/daftar";

/** CTA utama landing mengikuti status sesi pengunjung. */
export function landingPrimaryCta(hasSession: boolean): LandingLink {
  if (hasSession) {
    return { href: APP_HOME_PATH, label: "Buka dasbor" };
  }
  return { href: LANDING_SIGNUP_HREF, label: "Buat akun" };
}

/** Tautan akun landing untuk pengunjung tamu atau pengguna bersesi. */
export function landingAccountLinks(
  hasSession: boolean,
): readonly LandingLink[] {
  if (hasSession) {
    return [{ href: APP_HOME_PATH, label: "Buka dasbor" }];
  }
  return [
    { href: LANDING_LOGIN_HREF, label: "Masuk" },
    { href: LANDING_SIGNUP_HREF, label: "Buat akun" },
  ];
}

/** Satu tautan akun di drawer seluler agar tidak menduplikasi CTA header. */
export function landingDrawerAccountLink(hasSession: boolean): LandingLink {
  if (hasSession) {
    return { href: APP_HOME_PATH, label: "Buka dasbor" };
  }
  return { href: LANDING_LOGIN_HREF, label: "Masuk" };
}
