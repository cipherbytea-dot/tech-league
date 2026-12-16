import assert from "node:assert/strict";
import test from "node:test";

import type {
  AuthUser,
  ProjectDetail,
  Run,
  RunApprovals,
} from "@/lib/api/types";

import { buildLiveApprovalData, liveFindings } from "./live";
import { canOpenGate2Decision } from "./model";

const OWNER: AuthUser = {
  email: "pemilik@contoh.id",
  full_name: "Dr. Pemilik Sintetis",
  id: "user-owner",
  institution: "Universitas Contoh",
  role: "pengusul",
};

const REVIEWER_USER: AuthUser = {
  email: "peninjau@contoh.id",
  full_name: "Prof. Peninjau Sintetis",
  id: "reviewer-1",
  institution: "Universitas Contoh",
  role: "peninjau",
};

const PROJECT: ProjectDetail = {
  catatan_open: 1,
  created_at: "2026-12-12T10:00:00Z",
  data_consent_at: "2026-12-12T10:05:00Z",
  days_remaining_wib: 14,
  deadline_at: "2026-12-25T16:59:00Z",
  deadline_label: "25 Des 2026, 23.59 WIB",
  documents: [
    {
      created_at: "2026-12-12T10:10:00Z",
      id: "doc-draft-v2",
      kind: "draft",
      note: null,
      original_filename: "proposal_v2.docx",
      page_count: 18,
      size_bytes: 2048,
      version_label: "v2",
    },
    {
      created_at: "2026-12-12T10:08:00Z",
      id: "doc-draft-v1",
      kind: "draft",
      note: null,
      original_filename: "proposal_v1.docx",
      page_count: 17,
      size_bytes: 2000,
      version_label: "v1",
    },
    {
      created_at: "2026-12-12T11:00:00Z",
      id: "doc-endorsement-lama",
      kind: "endorsement",
      note: "Lama",
      original_filename: "pengesahan_lama.pdf",
      page_count: 1,
      size_bytes: 1000,
      version_label: null,
    },
    {
      created_at: "2026-12-12T12:00:00Z",
      id: "doc-endorsement-baru",
      kind: "endorsement",
      note: "Catatan pengesahan",
      original_filename: "pengesahan_baru.pdf",
      page_count: 1,
      size_bytes: 253952,
      version_label: null,
    },
  ],
  id: "project-1",
  institution: "Universitas Contoh",
  latest_run_id: "run-1",
  penggugur_open: 1,
  readiness_score: 70,
  retention_expires_at: "2026-12-19T10:00:00Z",
  reviewer: { full_name: "Prof. Peninjau Sintetis", id: "reviewer-1" },
  scheme_code: "PDP-2026",
  scheme_name: "Penelitian Dosen Pemula 2026",
  status: "awaiting_review",
  title: "Proposal Sintetis",
};

const RUN_AWAITING_GATE1: Run = {
  catatan_open: 1,
  error: null,
  finished_at: null,
  goal: "Periksa proposal",
  id: "run-1",
  penggugur_open: 1,
  plan: null,
  project_id: "project-1",
  readiness_score: 70,
  started_at: "2026-12-12T12:00:00Z",
  status: "awaiting_gate1",
};

const GATE1_APPROVALS: RunApprovals = {
  findings: [
    {
      finding_id: "finding-1",
      severity: "penggugur",
      suggested_action: "Perbaiki margin kiri.",
      title: "Margin kiri kurang",
    },
  ],
  gate2: null,
  pending_gate: 1,
  revisions_preview: [
    {
      after: "3,00 cm",
      before: "2,54 cm",
      element: "margin_kiri",
      finding_id: "finding-1",
    },
  ],
  run_id: "run-1",
};

const GATE2_APPROVALS: RunApprovals = {
  findings: [],
  gate2: {
    authorized: false,
    package: {
      filename: "paket_v3.zip",
      sha256: "hash-sintetis",
      size_bytes: 524288,
    },
    required_role: "peninjau",
  },
  pending_gate: 2,
  revisions_preview: [],
  run_id: "run-1",
};

test("liveFindings_memadukan_temuan_dengan_pratinjau_revisi_server", () => {
  const findings = liveFindings(GATE1_APPROVALS, "v2", "v3");
  assert.equal(findings.length, 1);
  const finding = findings[0];
  assert.ok(finding);
  assert.deepEqual(finding.editableProposal, {
    action: "set_margin",
    params: { cm: 3, side: "left" },
  });
  assert.equal(finding.title, "Margin kiri kurang");
  assert.equal(finding.oldLabel, "Lama (v2 · Draf)");
  assert.equal(finding.newLabel, "Baru (v3 · Pratinjau revisi)");
  assert.equal(finding.oldText, "2,54 cm");
  assert.equal(finding.newText, "3,00 cm");
  assert.match(finding.metadata, /Pratinjau Margin kiri/);
  const tanpaPratinjau = liveFindings(
    { ...GATE1_APPROVALS, revisions_preview: [] },
    "v2",
    "v3",
  );
  assert.equal(tanpaPratinjau[0]?.editableProposal, null);
  assert.equal(
    tanpaPratinjau[0]?.newText,
    "Belum ada pratinjau perubahan dari server.",
  );
});

test("buildLiveApprovalData_menyusun_layar_pengusul_dari_data_nyata", () => {
  const data = buildLiveApprovalData({
    approvals: GATE1_APPROVALS,
    project: PROJECT,
    referenceSummary: { problem: 0, review: 2, total: 15, verified: 13 },
    run: RUN_AWAITING_GATE1,
    user: OWNER,
  });
  assert.equal(data.role, "pengusul");
  assert.equal(data.draftVersion, "v2");
  assert.equal(data.nextVersion, "v3");
  assert.equal(data.draftFormat, "docx");
  assert.equal(data.pengusulName, "Dr. Pemilik Sintetis");
  assert.equal(data.peninjauName, "Prof. Peninjau Sintetis");
  assert.equal(data.gate1Submitted, false);
  assert.equal(data.gate2Authorized, false);
  assert.equal(data.gate2Rejected, false);
  assert.equal(data.canAuthorizeReviewer, false);
  assert.equal(data.contextNotice, null);
  assert.equal(data.roleNotice, null);
  assert.equal(data.endorsement.uploaded, true);
  assert.equal(data.endorsement.filename, "pengesahan_baru.pdf");
  assert.equal(data.endorsement.note, "Catatan pengesahan");
  assert.equal(data.referenceSummary.available, true);
  assert.equal(data.referenceSummary.verified, 13);
  assert.equal(data.finalPackage, null);
  assert.deepEqual(data.outputFiles, []);
});

test("buildLiveApprovalData_mengizinkan_peninjau_tertugas_pada_gerbang_2", () => {
  const data = buildLiveApprovalData({
    approvals: GATE2_APPROVALS,
    project: PROJECT,
    referenceSummary: null,
    run: { ...RUN_AWAITING_GATE1, status: "awaiting_gate2" },
    user: REVIEWER_USER,
  });
  assert.equal(data.role, "peninjau");
  assert.equal(data.canAuthorizeReviewer, true);
  assert.equal(data.gate1Submitted, true);
  assert.equal(data.pengusulName, "Pengusul");
  assert.equal(data.peninjauName, "Prof. Peninjau Sintetis");
  assert.equal(canOpenGate2Decision(data), true);
  assert.match(data.contextNotice ?? "", /tidak lagi dikirim server/);
  assert.equal(data.finalPackage?.filename, "paket_v3.zip");
  assert.deepEqual(data.outputFiles, ["paket_v3.zip"]);
  assert.equal(data.referenceSummary.available, false);
});

test("buildLiveApprovalData_menolak_peninjau_lain_dan_menandai_peran", () => {
  const data = buildLiveApprovalData({
    approvals: GATE2_APPROVALS,
    project: PROJECT,
    referenceSummary: null,
    run: { ...RUN_AWAITING_GATE1, status: "awaiting_gate2" },
    user: { ...REVIEWER_USER, id: "reviewer-lain" },
  });
  assert.equal(data.canAuthorizeReviewer, false);
  assert.match(data.roleNotice ?? "", /Hanya peninjau yang ditugaskan/);
  assert.equal(canOpenGate2Decision(data), false);
  const tanpaReviewer = buildLiveApprovalData({
    approvals: GATE2_APPROVALS,
    project: { ...PROJECT, reviewer: null },
    referenceSummary: null,
    run: { ...RUN_AWAITING_GATE1, status: "awaiting_gate2" },
    user: REVIEWER_USER,
  });
  assert.equal(tanpaReviewer.canAuthorizeReviewer, false);
  assert.equal(tanpaReviewer.roleNotice, "Peninjau belum ditugaskan untuk proyek ini.");
});

test("buildLiveApprovalData_mencerminkan_run_selesai_dan_ditolak", () => {
  const completed = buildLiveApprovalData({
    approvals: {
      ...GATE2_APPROVALS,
      gate2: {
        authorized: true,
        package: GATE2_APPROVALS.gate2?.package ?? null,
        required_role: "peninjau",
      },
    },
    project: PROJECT,
    referenceSummary: null,
    run: {
      ...RUN_AWAITING_GATE1,
      finished_at: "2026-12-11T13:05:00Z",
      status: "completed",
    },
    user: REVIEWER_USER,
  });
  assert.equal(completed.gate2Authorized, true);
  assert.equal(completed.gate2AuthorizedLabel, "11 Des 2026, 20.05 WIB");
  assert.equal(completed.gate2Rejected, false);

  const rejected = buildLiveApprovalData({
    approvals: GATE2_APPROVALS,
    project: PROJECT,
    referenceSummary: null,
    run: {
      ...RUN_AWAITING_GATE1,
      finished_at: "2026-12-11T13:04:00Z",
      status: "rejected",
    },
    user: REVIEWER_USER,
  });
  assert.equal(rejected.gate2Rejected, true);
  assert.equal(rejected.gate2Authorized, false);
  assert.equal(rejected.gate2AuthorizedLabel, null);
});
