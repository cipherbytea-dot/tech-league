import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import type { ProjectListItem } from "@/lib/api/types";

import { ProjectRow } from "./ProjectRow";

const PROJECT: ProjectListItem = {
  id: "project-1",
  title: "Proposal Uji",
  scheme_code: "",
  scheme_name: "",
  institution: "Universitas Contoh",
  proposal_type: "penelitian",
  status: "draft",
  deadline_at: null,
  deadline_label: null,
  days_remaining_wib: null,
  penggugur_open: 0,
  catatan_open: 0,
  readiness_score: null,
  latest_run_id: null,
  created_at: "2026-12-24T08:00:00Z",
  updated_at: "2026-12-24T08:00:00Z",
  awaiting_approval: false,
};

test("baris proyek menampilkan tombol hapus yang menyebut judul proyek", () => {
  const html = renderToStaticMarkup(
    <table>
      <tbody>
        <ProjectRow onDelete={() => {}} project={PROJECT} />
      </tbody>
    </table>,
  );

  assert.ok(html.includes('aria-label="Hapus proyek Proposal Uji"'));
  assert.ok(html.includes('title="Hapus proyek"'));
});
