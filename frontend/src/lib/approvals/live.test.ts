import assert from "node:assert/strict";
import test from "node:test";

import type {
  AuthUser,
  Finding,
  ProjectDetail,
  Run,
  RunApprovals,
} from "@/lib/api/types";
import { DEMO_SCHEME_NAMES } from "@/lib/demoSchemes";

import { buildLiveApprovalData, liveFindings } from "./live";

const OWNER: AuthUser = {
  email: "pemilik@contoh.id",
  full_name: "Dr. Pemilik Sintetis",
  id: "user-owner",
  institution: "Universitas Contoh",
  role: "peneliti",
};

const PROJECT: ProjectDetail = {
  catatan_open: 1,
  created_at: "2026-12-12T10:00:00Z",
  updated_at: "2026-12-12T10:10:00Z",
  awaiting_approval: true,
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
  scheme_code: "PDP-2026",
  scheme_name: DEMO_SCHEME_NAMES["PDP-2026"],
  status: "checking",
  title: "Proposal Sintetis",
};

const RUN_AWAITING_APPROVAL: Run = {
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
  status: "awaiting_approval",
};

const APPROVALS: RunApprovals = {
  findings: [
    {
      finding_id: "finding-1",
      severity: "penggugur",
      suggested_action: "Perbaiki margin kiri.",
      title: "Margin kiri kurang",
    },
  ],
  pending_approval: true,
  revisions_preview: [
    {
      after: "3,00 cm",
      before: "2,54 cm",
      element: "margin_kiri",
      finding_id: "finding-1",
    },
  ],
  run_id: "run-1",
  status: "awaiting_approval",
};

const DETAIL: Finding = {
  code: "MARGIN_KIRI_MIN",
  confidence: "pasti",
  description: "Margin kiri di bawah batas.",
  evidence: {
    draft_locator: { char: 0, paragraph: 0, section: 0 },
    draft_page: 12,
    excerpt: "Margin kiri 2,54 cm.",
    guide_page: 8,
  },
  id: "finding-1",
  proposal: null,
  severity: "penggugur",
  status: "open",
  title: "Margin kiri kurang",
};

test("liveFindings_memadukan_temuan_dengan_pratinjau_revisi_server", () => {
  const findings = liveFindings(APPROVALS, "v2", "v3");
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
    { ...APPROVALS, revisions_preview: [] },
    "v2",
    "v3",
  );
  assert.equal(tanpaPratinjau[0]?.editableProposal, null);
  assert.equal(
    tanpaPratinjau[0]?.newText,
    "Belum ada pratinjau perubahan dari server.",
  );
});

test("liveFindings_menggabungkan_bukti_dan_keyakinan_berdasarkan_id", () => {
  const [finding] = liveFindings(APPROVALS, "v2", "v3", [
    DETAIL,
    { ...DETAIL, confidence: "model", id: "finding-lain" },
  ]);
  assert.ok(finding);
  assert.equal(finding.confidence, "pasti");
  assert.deepEqual(finding.evidence, {
    draftLocator: { char: 0, paragraph: 0, section: 0 },
    draftPage: 12,
    excerpt: "Margin kiri 2,54 cm.",
    guidePage: 8,
  });
  assert.equal(finding.title, "Margin kiri kurang");
});

test("liveFindings_menandai_bukti_belum_ada_saat_rincian_tidak_termuat", () => {
  const tanpaRincian = liveFindings(APPROVALS, "v2", "v3", null);
  assert.equal(tanpaRincian[0]?.confidence, null);
  assert.equal(tanpaRincian[0]?.evidence, null);

  const idBerbeda = liveFindings(APPROVALS, "v2", "v3", [
    { ...DETAIL, id: "finding-lain" },
  ]);
  assert.equal(idBerbeda[0]?.confidence, null);
  assert.equal(idBerbeda[0]?.evidence, null);
});

test("buildLiveApprovalData_menyusun_layar_peneliti_dari_data_nyata", () => {
  const data = buildLiveApprovalData({
    approvals: APPROVALS,
    findingDetails: [DETAIL],
    project: PROJECT,
    referenceSummary: { problem: 0, review: 2, total: 15, verified: 13 },
    run: RUN_AWAITING_APPROVAL,
    user: OWNER,
  });
  assert.equal(data.draftVersion, "v2");
  assert.equal(data.nextVersion, "v3");
  assert.equal(data.draftFormat, "docx");
  assert.equal(data.researcherName, "Dr. Pemilik Sintetis");
  assert.equal(data.pendingApproval, true);
  assert.equal(data.findings[0]?.confidence, "pasti");
  assert.equal(data.findings[0]?.evidence?.guidePage, 8);
  assert.equal(data.runStatus, "awaiting_approval");
  assert.equal(data.contextNotice, null);
  assert.equal(data.decidedAtLabel, null);
  assert.equal(data.endorsement.uploaded, true);
  assert.equal(data.endorsement.filename, "pengesahan_baru.pdf");
  assert.equal(data.endorsement.note, "Catatan pengesahan");
  assert.equal(data.referenceSummary.available, true);
  assert.equal(data.referenceSummary.verified, 13);
  assert.equal(data.finalPackage, null);
  assert.deepEqual(data.outputFiles, []);
});

test("buildLiveApprovalData_memberi_catatan_saat_tanpa_temuan_terbuka", () => {
  const data = buildLiveApprovalData({
    approvals: { ...APPROVALS, findings: [], revisions_preview: [] },
    project: PROJECT,
    referenceSummary: null,
    run: RUN_AWAITING_APPROVAL,
    user: OWNER,
  });
  assert.equal(data.findings.length, 0);
  assert.match(data.contextNotice ?? "", /Simpan Persetujuan Final/);
  assert.equal(data.referenceSummary.available, false);
});

test("buildLiveApprovalData_mencerminkan_run_selesai_dan_gagal", () => {
  const completed = buildLiveApprovalData({
    approvals: { ...APPROVALS, pending_approval: false },
    project: PROJECT,
    referenceSummary: null,
    run: {
      ...RUN_AWAITING_APPROVAL,
      finished_at: "2026-12-11T13:05:00Z",
      status: "completed",
    },
    user: OWNER,
  });
  assert.equal(completed.pendingApproval, false);
  assert.equal(completed.runStatus, "completed");
  assert.equal(completed.decidedAtLabel, "11 Des 2026, 20.05 WIB");

  const failed = buildLiveApprovalData({
    approvals: { ...APPROVALS, pending_approval: false },
    project: PROJECT,
    referenceSummary: null,
    run: {
      ...RUN_AWAITING_APPROVAL,
      finished_at: "2026-12-11T13:04:00Z",
      status: "failed",
    },
    user: OWNER,
  });
  assert.equal(failed.runStatus, "failed");
  assert.equal(failed.decidedAtLabel, "11 Des 2026, 20.04 WIB");
});


test("buildLiveApprovalData_menampilkan_temuan_selesai_yang_sudah_diputuskan", () => {
  const findings: Finding[] = [
    {
      code: "MARGIN_KIRI",
      confidence: "pasti",
      description: "Margin kiri 2,54 cm.",
      evidence: {
        draft_locator: null,
        draft_page: 3,
        excerpt: "2,54 cm",
        guide_page: 2,
      },
      id: "finding-done-1",
      proposal: null,
      severity: "penggugur",
      status: "accepted",
      title: "Margin kiri kurang",
    },
    {
      code: "SITASI_GAYA",
      confidence: "pasti",
      description: "Gaya sitasi belum konsisten.",
      evidence: {
        draft_locator: null,
        draft_page: 4,
        excerpt: "Gaya campuran",
        guide_page: 5,
      },
      id: "finding-done-2",
      proposal: null,
      severity: "catatan",
      status: "rejected",
      title: "Gaya sitasi",
    },
  ];
  const data = buildLiveApprovalData({
    approvals: {
      ...APPROVALS,
      findings: [],
      pending_approval: false,
      revisions_preview: [],
    },
    automaticDecision: true,
    project: PROJECT,
    referenceSummary: null,
    run: {
      ...RUN_AWAITING_APPROVAL,
      finished_at: "2026-12-11T13:05:00Z",
      status: "completed",
    },
    runFindings: findings,
    user: OWNER,
  });
  assert.equal(data.pendingApproval, false);
  assert.equal(data.automaticDecision, true);
  assert.equal(data.findings.length, 2);
  assert.equal(data.decisions["finding-done-1"]?.decision, "accept");
  assert.equal(data.decisions["finding-done-2"]?.decision, "reject");
  assert.match(data.findings[0]?.metadata ?? "", /Disetujui/);
});
