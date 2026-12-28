import { NextResponse, type NextRequest } from "next/server";

import {
  hasValidSessionCookie,
  isAuthRoute,
  landingRedirectForSession,
  requiresAuth,
} from "@/lib/auth/guards";
import { ACCESS_TOKEN_KEY, TOKEN_EXPIRY_KEY } from "@/lib/auth/token";

/**
 * Gerbang sesi di server agar halaman terlindungi tidak sempat dirender
 * sebelum pengalihan ke form masuk. Token dibaca dari cookie yang ditulis
 * bersama localStorage oleh `saveAccessToken`.
 */
export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const valid = hasValidSessionCookie({
    token: request.cookies.get(ACCESS_TOKEN_KEY)?.value,
    expiry: request.cookies.get(TOKEN_EXPIRY_KEY)?.value,
  });

  const homeTarget = landingRedirectForSession(pathname, valid);
  if (homeTarget) {
    const homeUrl = request.nextUrl.clone();
    homeUrl.pathname = homeTarget;
    homeUrl.search = "";
    return NextResponse.redirect(homeUrl);
  }

  if (isAuthRoute(pathname) || !requiresAuth(pathname) || valid) {
    return NextResponse.next();
  }

  const loginUrl = request.nextUrl.clone();
  loginUrl.pathname = "/login";
  loginUrl.search = "";
  loginUrl.searchParams.set("next", `${pathname}${request.nextUrl.search}`);
  return NextResponse.redirect(loginUrl);
}

export const config = {
  matcher: [
    "/",
    "/beranda/:path*",
    "/projects/:path*",
    "/ruang-kerja/:path*",
    "/pemeriksaan/:path*",
    "/persetujuan/:path*",
    "/riwayat/:path*",
  ],
};
