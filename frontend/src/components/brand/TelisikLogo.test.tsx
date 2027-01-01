import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { AuthBrandBar } from "@/components/auth/AuthBrandBar";
import { LandingLogo } from "@/components/landing/LandingLogo";
import { Brand } from "@/components/layout/Brand";

const NEW_LOGO_PATH =
  "M180 184 H292 V222 H276 L272 202 H247 V290 L264 294 V308 H208 V294 L225 290 V202 H200 L196 222 H180 Z";
const OLD_DOCUMENT_LOGO_PATH = "M6 3.5h8l4 4v13H6z";

test("brand_memakai_logo_telisik_baru_bukan_ikon_dokumen_lama", () => {
  const html = renderToStaticMarkup(<Brand />);
  assert.ok(html.includes(NEW_LOGO_PATH));
  assert.ok(html.includes('viewBox="0 0 512 512"'));
  assert.ok(!html.includes(OLD_DOCUMENT_LOGO_PATH));
});

test("landing_logo_memakai_logo_telisik_baru", () => {
  const html = renderToStaticMarkup(<LandingLogo className="size-6" />);
  assert.ok(html.includes(NEW_LOGO_PATH));
  assert.ok(html.includes('viewBox="0 0 512 512"'));
  assert.ok(html.includes('aria-hidden="true"'));
});

test("brand_bawaan_tetap_memakai_ukuran_standar", () => {
  const html = renderToStaticMarkup(<Brand />);
  assert.ok(html.includes("size-8"));
  assert.ok(html.includes("text-[18px]"));
});

test("auth_brand_bar_memakai_brand_ukuran_besar", () => {
  const html = renderToStaticMarkup(<AuthBrandBar />);
  assert.ok(html.includes("size-11"));
  assert.ok(html.includes("text-[24px]"));
  assert.ok(html.includes("text-xs"));
});
