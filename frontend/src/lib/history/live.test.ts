import assert from "node:assert/strict";
import test from "node:test";

import type {
  ArtifactSummary,
  AuditEntry,
  AuthUser,
  ProjectDetail,
  ProjectRunTimelineItem,
  Reference,
  RevisionDiff,
  RevisionSummary,
} from "@/lib/api/types";

import { buildLiveHistoryData, liveVersions } from "./live";

const USER: AuthUser = {
  email: "pengusul@contoh.id",
  full_name: "Dr. Pengusul Sintetis",
  id: "user-1",
  institution: "Universitas Contoh",
  role: "pengusul",
};

const PROJECT: ProjectDetail = {
  catatan_open: 0,
  created_at: "2026-12-10T06:00:00Z",
  data_consent_at: "2026-12-10T06:05:00Z",
  days_remaining_wib: 10,
  deadline_at: "2026-12-25T16:59:00Z",
  deadline_label: "25 Des 2026, 23.59 WIB",
  documents: [
    {
      created_at: "2026-12-10T07:00:00Z",
      id: "doc-v1",
      kind: "draft",
      note: null,
      original_filename: "proposal_v1.pdf",
      page_count: 18,
      size_bytes: 1000,
      version_label: "v1",
    },
    {
      created_at: "2026-12-11T10:00:00Z",
      id: "doc-v2",
      kind: "draft",
      note: null,
      original_filename: "proposal_v2.docx",
      page_count: 19,
      size_bytes: 2000,
      version_label: "v2",
    },
    {
      created_at: "2026-12-11T19:30:00Z",
      id: "doc-v3",
      kind: "draft",
      note: null,
      original_filename: "proposal_v3.docx",
      page_count: 20,
      size_bytes: 3000,
      version_label: "v3",
    },
    {
      created_at: "2026-12-11T19:00:00Z",
      id: "doc-endorse",
      kind: "endorsement",
      note: null,
      original_filename: "pengesahan.pdf",
      page_count: 1,
      size_bytes: 500,
      version_label: null,
    },
  ],
  id: "project-1",
  institution: "Universitas Contoh",
  latest_run_id: "run-3",
  penggugur_open: 0,
  readiness_score: 100,
  retention_expires_at: "2026-12-17T06:05:00Z",
  reviewer: { full_name: "Prof. Peninjau Sintetis", id: "reviewer-1" },
  scheme_code: "PDP-2026",
  scheme_name: "Penelitian Dosen Pemula 2026",
  status: "submitted",
  title: "Proposal Sintetis",
};

const RUNS: ProjectRunTimelineItem[] = [
  {
    catatan_open: 0,
    created_at: "2026-12-11T19:30:00Z",
    finding_codes: [],
    fixed_codes: ["SPASI_BARIS", "ANGGARAN_MELEBIHI_BATAS"],
    id: "run-3",
    penggugur_open: 0,
    readiness_score: 100,
    revision_id: "rev-1",
    status: "completed",
  },
  {
    catatan_open: 1,
    created_at: "2026-12-11T10:00:00Z",
    finding_codes: ["SPASI_BARIS", "ANGGARAN_MELEBIHI_BATAS"],
    fixed_codes: ["MARGIN_KIRI_MIN"],
    id: "run-2",
    penggugur_open: 1,
    readiness_score: 60,
    revision_id: null,
    status: "completed",
  },
  {
    catatan_open: 0,
    created_at: "2026-12-10T07:00:00Z",
    finding_codes: ["MARGIN_KIRI_MIN"],
    fixed_codes: [],
    id: "run-1",
    penggugur_open: 0,
    readiness_score: 40,
    revision_id: null,
    status: "failed",
  },
];

const REFERENCE: Reference = {
  authors: "Pratama & Sari",
  checked_at: "2026-12-11T20:00:00Z",
  doi: "10.5555/x",
  id: "ref-1",
  journal: "Jurnal",
  metadata_match: null,
  raw_text: "Pratama & Sari 2023",
  retraction_note: null,
  status: "verified",
  title: "LoRa",
  verified_via: "doaj",
  year: 2023,
};

const REVISION: RevisionSummary = {
  base_document_id: "doc-v2",
  created_at: "2026-12-11T19:00:00Z",
  id: "rev-1",
  output_document_id: "doc-v3",
  run_id: "run-3",
  status: "draft",
};

const DIFF: RevisionDiff = {
  base: { document_id: "doc-v2", filename: "proposal_v2.docx", version_label: "v2" },
  changes: [
    {
      after: "1.50",
      before: "1.15",
      confidence: "pasti",
      element: "spasi_baris",
      finding_id: "f-1",
      locator: null,
    },
  ],
  output: { document_id: "doc-v3", filename: "proposal_v3.docx", version_label: "v3" },
  revision_id: "rev-1",
  summary: { changed: 1, skipped: 0, warnings: 0 },
};

const ARTIFACT: ArtifactSummary = {
  created_at: "2026-12-11T19:45:00Z",
  id: "artifact-1",
  kind: "revision_docx",
  sha256: "hash",
  size_bytes: 3000,
};

const AUDIT: AuditEntry = {
  action: "project.created",
  actor: { full_name: "Dr. Pengusul Sintetis", id: "user-1", role: "pengusul" },
  created_at: "2026-12-10T06:00:00Z",
  id: "audit-1",
  metadata: null,
  target_id: "project-1",
  target_type: "project",
};

test("liveVersions_mengurutkan_run_menjadi_versi_dan_menautkan_dokumen", () => {
  const versions = liveVersions(RUNS, PROJECT);
  assert.deepEqual(
    versions.map((item) => item.version),
    ["v1", "v2", "v3"],
  );
  assert.equal(versions[0]?.documentId, "doc-v1");
  assert.equal(versions[0]?.formatLabel, "PDF · Perkiraan");
  assert.equal(versions[2]?.isFinal, true);
  assert.equal(versions[2]?.title, "Berkas Final Disahkan");
  assert.equal(versions[2]?.compareKey, null);
  assert.equal(versions[1]?.compareKey, "v2-v3");
  assert.equal(versions[0]?.compareKey, null);
  assert.equal(versions[2]?.filename, "proposal_v3.docx");
});

test("buildLiveHistoryData_jujur_saat_audit_dan_endpoint_diff_belum_tersedia", () => {
  const data = buildLiveHistoryData({
    artifacts: [ARTIFACT],
    audit: null,
    auditUnavailable: true,
    diffs: {},
    monitoring: { alerts: [], jobs: [] },
    monitoringUnavailable: false,
    now: "2026-12-12T03:00:00Z",
    project: PROJECT,
    references: [REFERENCE],
    revisions: null,
    runs: RUNS,
    user: USER,
  });
  assert.equal(data.audit.length, 0);
  assert.match(data.auditNotice ?? "", /belum tersedia di server/);
  assert.equal(data.finalDocumentId, "doc-v3");
  assert.equal(data.finalArtifactId, "artifact-1");
  assert.match(
    data.comparisons["v2-v3"]?.notice ?? "",
    /Rincian diff lengkap belum tersedia/,
  );
  assert.equal(data.monitoring.canRunNow, true);
  assert.equal(data.appendix.complianceCards[3]?.tone, "success");
  assert.equal(data.versions[2]?.isFinal, true);
});

test("buildLiveHistoryData_memakai_diff_server_dan_audit_yang_tersedia", () => {
  const data = buildLiveHistoryData({
    artifacts: null,
    audit: [AUDIT],
    auditUnavailable: false,
    diffs: { "rev-1": DIFF },
    monitoring: { alerts: [], jobs: [] },
    monitoringUnavailable: false,
    now: "2026-12-12T03:00:00Z",
    project: PROJECT,
    references: [REFERENCE],
    revisions: [REVISION],
    runs: RUNS,
    user: USER,
  });
  assert.equal(data.audit.length, 1);
  assert.equal(data.auditNotice, null);
  assert.equal(data.comparisons["v2-v3"]?.notice, null);
  assert.equal(data.comparisons["v2-v3"]?.changes[0]?.title, "Penyesuaian Spasi Baris Badan Teks");
  assert.equal(data.comparisons["v2-v3"]?.baseTitle, "v2 · Pemeriksaan Draf Word");
  assert.equal(data.audit[0]?.actorLabel, "Pengusul · Dr. Pengusul Sintetis");
});

test("buildLiveHistoryData_menahan_aksi_pemantauan_untuk_peninjau_atau_proyek_belum_terkirim", () => {
  const reviewer: AuthUser = { ...USER, role: "peninjau" };
  const data = buildLiveHistoryData({
    artifacts: null,
    audit: [],
    auditUnavailable: false,
    diffs: {},
    monitoring: { alerts: [], jobs: [] },
    monitoringUnavailable: false,
    now: "2026-12-12T03:00:00Z",
    project: { ...PROJECT, status: "awaiting_review" },
    references: [REFERENCE],
    revisions: null,
    runs: RUNS,
    user: reviewer,
  });
  assert.equal(data.canManage, false);
  assert.equal(data.monitoring.canRunNow, false);
  assert.match(data.monitoring.notice ?? "", /setelah proyek terkirim/);
  assert.equal(data.versions[2]?.isFinal, false);
  assert.equal(data.versions[2]?.title, "Pemeriksaan Draf Word");
  assert.equal(data.finalDocumentId, null);
  assert.equal(data.finalFilename, null);
});
