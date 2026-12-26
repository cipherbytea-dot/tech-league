import assert from "node:assert/strict";
import test from "node:test";

import { demoApprovalData } from "@/lib/approvals/demo";
import { demoHistoryData } from "@/lib/history/demo";
import { DEMO_PROJECTS } from "@/lib/home/demo";
import { DEMO_RULESETS } from "@/lib/new-project/demo";
import { DEMO_PROJECT } from "@/lib/tracking/demo";
import { DEMO_FINDINGS } from "@/lib/workspace/demo";

import { DEMO_SCHEME_NAMES, type DemoSchemeCode } from "./demoSchemes";

function expectedName(code: string): string {
  assert.ok(code in DEMO_SCHEME_NAMES, `kode skema demo tidak dikenal: ${code}`);
  return DEMO_SCHEME_NAMES[code as DemoSchemeCode];
}

test("nama_skema_demo_mengikuti_empat_skema_kanonik", () => {
  assert.deepEqual(DEMO_SCHEME_NAMES, {
    "PD-2026": "Pendidikan (2026)",
    "PDP-2026": "Penelitian Dosen Pemula (2026)",
    "PPS-2026": "Pengabdian kepada Masyarakat (2026)",
    "PT-2026": "Penelitian Terapan (2026)",
  });
});

test("data_demo_beranda_proyek_baru_pelacakan_dan_riwayat_seragam", () => {
  for (const ruleset of DEMO_RULESETS) {
    assert.equal(ruleset.name, expectedName(ruleset.scheme_code));
  }
  for (const project of DEMO_PROJECTS) {
    assert.equal(project.scheme_name, expectedName(project.scheme_code));
  }
  assert.equal(DEMO_PROJECT.scheme_name, expectedName(DEMO_PROJECT.scheme_code));
  const historyProject = demoHistoryData().project;
  assert.equal(
    historyProject.scheme_name,
    expectedName(historyProject.scheme_code),
  );
});

test("data_demo_persetujuan_memakai_nama_skema_kanonik", () => {
  for (const scenario of ["menunggu", "terkirim"] as const) {
    assert.equal(
      demoApprovalData(scenario).schemeName,
      DEMO_SCHEME_NAMES["PDP-2026"],
    );
  }
});

test("teks_demo_ruang_kerja_menyebut_nama_skema_kanonik", () => {
  const canonical = DEMO_SCHEME_NAMES["PDP-2026"];
  const finding = (id: string) => {
    const item = DEMO_FINDINGS.find((findingItem) => findingItem.id === id);
    assert.ok(item, id);
    return item;
  };

  assert.ok(finding("demo-finding-01").description?.includes(canonical));
  for (const id of [
    "demo-finding-01",
    "demo-finding-02",
    "demo-finding-03",
    "demo-finding-08",
  ]) {
    assert.ok(finding(id).ruleNote?.includes(canonical), id);
  }
});
