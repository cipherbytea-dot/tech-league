import type {
  Confidence,
  FindingStatus,
  MetadataMatch,
  Reference,
  ReferenceStatus,
  Severity,
  VerificationAttempt,
  VerificationSource,
} from "@/lib/api/types";
import { DEMO_SCHEME_NAMES } from "@/lib/demoSchemes";

import {
  makeFindingView,
  summarizeFindings,
} from "./findings";
import type {
  ComparisonRow,
  FindingView,
  MeasurementSummary,
  ReferenceView,
  ReplacementSuggestion,
  WorkspaceAgentStep,
} from "./model";
import {
  countsFromViews,
  referenceViewFromReference,
} from "./references";

const CHECKED_AT = "2026-12-12T13:02:00Z";
const ATTEMPT_TIME = "2026-12-12T13:00:00Z";
const DEMO_SCHEME_NAME = DEMO_SCHEME_NAMES["PDP-2026"];

export const DEMO_AGENT_STEPS: WorkspaceAgentStep[] = [
  { step: 1, label: "Membaca dokumen", note: "18 halaman · 2 bagian", status: "done" },
  { step: 2, label: "Mengukur format", note: "Word · Pasti", status: "done" },
  { step: 3, label: "Menyusun daftar periksa", note: "Aturan tersimpan dipakai", status: "done" },
  { step: 4, label: "Memeriksa kepatuhan", note: "Kelengkapan & anggaran", status: "done" },
  { step: 5, label: "Lintas-cek sitasi", note: "Cek 2 arah selesai", status: "done" },
  { step: 6, label: "Memeriksa konsistensi angka", note: "Angka konsisten", status: "done" },
  { step: 7, label: "Menanyakan Crossref", note: "15 rujukan diperiksa", status: "done" },
  { step: 8, label: "Menanyakan OpenAlex", note: "Sumber cadangan diperiksa", status: "done" },
  { step: 9, label: "Menanyakan DOAJ", note: "3 sumber terbuka", status: "done" },
  { step: 10, label: "Menghitung skor kesiapan", note: "Skor 15 dari 100", status: "done" },
  { step: 11, label: "Mencari pengganti terverifikasi", note: "1 kandidat ditemukan", status: "done" },
  { step: 12, label: "Menyusun usulan perbaikan", note: "8 usulan siap", status: "done" },
  { step: 13, label: "Peninjauan hasil atas temuan pemeriksaan", note: "Diputuskan otomatis", status: "done" },
  { step: 14, label: "Menulis berkas revisi", note: "Berkas revisi baru ditulis", status: "done" },
  { step: 15, label: "Mengirim paket final", note: "Paket final terkirim", status: "done" },
];

interface FindingSeed {
  id: string;
  code: string;
  title: string;
  description: string;
  severity: Severity;
  confidence: Confidence;
  status: FindingStatus;
  guidePage: number | null;
  draftPage: number | null;
  excerpt: string | null;
  ruleQuote: string;
  ruleNote: string;
  draftQuote: string | null;
  draftNote: string | null;
  detailNote: string;
  listSubtitle: string;
  proposalAction: string | null;
  revisionNotePrefill: string | null;
}

function demoFinding(seed: FindingSeed): FindingView {
  return makeFindingView({
    id: seed.id,
    code: seed.code,
    title: seed.title,
    description: seed.description,
    severity: seed.severity,
    confidence: seed.confidence,
    status: seed.status,
    guidePage: seed.guidePage,
    draftPage: seed.draftPage,
    excerpt: seed.excerpt,
    ruleQuote: seed.ruleQuote,
    ruleNote: seed.ruleNote,
    draftQuote: seed.draftQuote,
    draftNote: seed.draftNote,
    detailNote: seed.detailNote,
    listSubtitle: seed.listSubtitle,
    proposalAction: seed.proposalAction,
    revisionNotePrefill: seed.revisionNotePrefill,
  });
}

export const DEMO_FINDINGS: FindingView[] = [
  demoFinding({
    id: "demo-finding-01",
    code: "ANGGARAN_MELEBIHI_BATAS",
    title: "Total anggaran melebihi batas skema",
    description: `Jumlah rincian biaya pada tabel RAB Anda melebihi plafon maksimal skema ${DEMO_SCHEME_NAME}.`,
    severity: "penggugur",
    confidence: "pasti",
    status: "open",
    guidePage: 8,
    draftPage: 14,
    excerpt: "Rp 54.800.000",
    ruleQuote: "Maks. Rp 50.000.000",
    ruleNote: `Plafon dana skema ${DEMO_SCHEME_NAME}.`,
    draftQuote: "Rp 54.800.000",
    draftNote: "Selisih Rp 4.800.000 pada pos peralatan sensor.",
    detailNote: "Angka anggaran perlu disesuaikan langsung oleh peneliti.",
    listSubtitle: "Panduan hal. 8 · Draf hal. 14 · Hitung pasti",
    proposalAction: null,
    revisionNotePrefill:
      "Kurangi pos peralatan sensor sebesar Rp 4.800.000 agar total anggaran sesuai batas maksimal Rp 50.000.000.",
  }),
  demoFinding({
    id: "demo-finding-02",
    code: "REFERENSI_DITARIK",
    title: "1 referensi sudah ditarik oleh penerbit",
    description:
      "Satu rujukan dalam daftar pustaka berstatus sudah ditarik oleh penerbit. Sistem tidak menuduh penulis; sebaiknya rujukan diganti dengan artikel aktif.",
    severity: "penggugur",
    confidence: "pasti",
    status: "open",
    guidePage: 9,
    draftPage: 19,
    excerpt: "Wijaya et al. (2023) — Sensor Salinitas Tambak",
    ruleQuote: "Rujukan wajib artikel aktif dan terverifikasi.",
    ruleNote: `Panduan etika publikasi skema ${DEMO_SCHEME_NAME}.`,
    draftQuote: "Wijaya et al. (2023) — Sensor Salinitas Tambak",
    draftNote:
      "Daftar Pustaka #7 terdeteksi ditarik penerbit pada 18 Agu 2024.",
    detailNote: "Ganti rujukan #7 dengan artikel aktif yang terverifikasi.",
    listSubtitle: "Daftar Pustaka #7 · Draf hal. 19 · Crossref",
    proposalAction: null,
    revisionNotePrefill:
      "Ganti rujukan #7 (Wijaya et al., 2023) dengan artikel aktif yang terverifikasi.",
  }),
  demoFinding({
    id: "demo-finding-03",
    code: "PENGESAHAN_HILANG",
    title: "Halaman pengesahan belum ditemukan",
    description:
      "Panduan mewajibkan halaman pengesahan, tetapi bagian itu belum terdeteksi pada draf Anda.",
    severity: "penggugur",
    confidence: "pasti",
    status: "open",
    guidePage: 4,
    draftPage: null,
    excerpt: null,
    ruleQuote: "Dokumen wajib memuat halaman pengesahan.",
    ruleNote: `Bagian awal proposal skema ${DEMO_SCHEME_NAME}.`,
    draftQuote: null,
    draftNote: "Tidak ada halaman pengesahan pada 18 halaman draf.",
    detailNote:
      "Unggah halaman pengesahan atau gabungkan ke draf berikutnya.",
    listSubtitle: "Panduan hal. 4 · Seluruh draf",
    proposalAction: null,
    revisionNotePrefill:
      "Lengkapi halaman pengesahan bertanda tangan sebelum mengirim proposal.",
  }),
  demoFinding({
    id: "demo-finding-04",
    code: "SPASI_BARIS",
    title: "Spasi baris badan teks 1.15 (seharusnya 1.5)",
    description:
      "Paragraf badan teks memakai spasi baris 1.15, sedangkan panduan menetapkan 1.5.",
    severity: "catatan",
    confidence: "pasti",
    status: "open",
    guidePage: 5,
    draftPage: 2,
    excerpt: "Spasi baris 1.15",
    ruleQuote: "Spasi baris 1,5.",
    ruleNote: "Ketentuan format badan naskah.",
    draftQuote: "1.15",
    draftNote: "Berlaku pada halaman 2-17 bagian badan teks.",
    detailNote:
      "Usulan perubahan spasi baris dapat diterapkan pada revisi berikutnya.",
    listSubtitle: "Panduan hal. 5 · Draf hal. 2-17 · Word pasti",
    proposalAction: "set_line_spacing",
    revisionNotePrefill: "Ubah spasi baris badan teks dari 1.15 menjadi 1.5.",
  }),
  demoFinding({
    id: "demo-finding-05",
    code: "SITASI_PUSTAKA_TAK_DIKUTIP",
    title: "2 entri daftar pustaka belum pernah dikutip",
    description:
      "Dua entri daftar pustaka tidak ditemukan sebagai sitasi di badan teks.",
    severity: "catatan",
    confidence: "pasti",
    status: "open",
    guidePage: 10,
    draftPage: null,
    excerpt: null,
    ruleQuote: "Setiap entri daftar pustaka wajib dikutip di badan teks.",
    ruleNote: "Pemeriksaan sitasi dua arah.",
    draftQuote: "#11 Nugroho (2020); #14 Lestari (2020)",
    draftNote: "Kedua nomor tidak muncul di badan teks.",
    detailNote:
      "Kutip entri tersebut di badan teks atau rapikan daftar pustaka.",
    listSubtitle: "Pustaka #11, #14 · Cek 2 arah",
    proposalAction: null,
    revisionNotePrefill:
      "Gunakan sitasi untuk entri #11 dan #14 di badan teks atau hapus dari daftar pustaka.",
  }),
  demoFinding({
    id: "demo-finding-06",
    code: "REFERENSI_BELUM_TERVERIFIKASI",
    title: "Rujukan #12 belum ditemukan di tiga sumber terbuka",
    description:
      "Rujukan Nugroho (2021) belum ditemukan di Crossref, OpenAlex, maupun DOAJ. Status ini indikatif dan bukan tuduhan.",
    severity: "catatan",
    confidence: "model",
    status: "open",
    guidePage: 6,
    draftPage: 15,
    excerpt: "Nugroho (2021) — Prosiding Lokal",
    ruleQuote: "Gunakan rujukan yang dapat diverifikasi.",
    ruleNote: "Panduan penulisan daftar pustaka.",
    draftQuote: "Nugroho (2021) — Prosiding Lokal",
    draftNote: "Belum ditemukan di tiga sumber terbuka.",
    detailNote:
      "Periksa kembali penulisan judul, penulis, atau tahun; rujukan dapat dicek ulang dari tab Daftar Pustaka.",
    listSubtitle: "Panduan hal. 6 · Draf hal. 15 · Perkiraan model",
    proposalAction: null,
    revisionNotePrefill:
      "Lengkapi metadata rujukan #12 (Nugroho, 2021) atau ganti dengan artikel yang terverifikasi.",
  }),
  demoFinding({
    id: "demo-finding-07",
    code: "ISTILAH_ASING",
    title: "Istilah asing belum dimiringkan secara konsisten",
    description:
      "Beberapa istilah asing pada badan teks belum konsisten dimiringkan.",
    severity: "catatan",
    confidence: "model",
    status: "open",
    guidePage: 7,
    draftPage: 4,
    excerpt: "sensor, monitoring",
    ruleQuote: "Istilah asing ditulis miring.",
    ruleNote: "Ketentuan gaya penulisan naskah.",
    draftQuote: "sensor, monitoring",
    draftNote: "Ditemukan pada halaman 4-12.",
    detailNote:
      "Periksa manual karena pemeriksaan ini memakai model bahasa.",
    listSubtitle: "Panduan hal. 7 · Draf hal. 4-12 · Perkiraan model",
    proposalAction: null,
    revisionNotePrefill:
      "Miringkan istilah asing (sensor, monitoring) secara konsisten pada badan teks.",
  }),
  demoFinding({
    id: "demo-finding-08",
    code: "DURASI_TIDAK_KONSISTEN",
    title: "Durasi penelitian belum konsisten antara ringkasan dan jadwal",
    description:
      "Ringkasan menyebut 8 bulan, sedangkan tabel jadwal menjumlahkan 10 bulan.",
    severity: "catatan",
    confidence: "pasti",
    status: "open",
    guidePage: 11,
    draftPage: 3,
    excerpt: "8 bulan · 10 bulan",
    ruleQuote: "Durasi penelitian 6-12 bulan dan konsisten.",
    ruleNote: `Ketentuan ruang lingkup skema ${DEMO_SCHEME_NAME}.`,
    draftQuote: "8 bulan (ringkasan) · 10 bulan (jadwal)",
    draftNote: "Halaman 3 dan 16.",
    detailNote: "Samakan durasi pada ringkasan dan jadwal sebelum diajukan.",
    listSubtitle: "Panduan hal. 11 · Draf hal. 3 & 16 · Hitung pasti",
    proposalAction: null,
    revisionNotePrefill:
      "Samakan durasi penelitian pada ringkasan dan tabel jadwal.",
  }),
];

export const DEMO_TRIAGE_SUMMARY = summarizeFindings(DEMO_FINDINGS);

interface ReferenceSeed {
  number: number;
  doi: string | null;
  title: string;
  authors: string;
  year: number;
  journal: string | null;
  status: ReferenceStatus;
  verifiedVia: VerificationSource | null;
  metadataMatch?: MetadataMatch | null;
  retractionNote?: string | null;
  draftPage: number;
  listSubtitle?: string;
  description?: string;
  comparisonHeading?: string;
  comparisonRows?: ComparisonRow[];
  replacement?: ReplacementSuggestion | null;
}

function demoReference(seed: ReferenceSeed): ReferenceView {
  const reference: Reference = {
    id: `demo-ref-${String(seed.number).padStart(2, "0")}`,
    raw_text: `${seed.authors} (${seed.year}) — ${seed.title}`,
    doi: seed.doi,
    title: seed.title,
    authors: seed.authors,
    year: seed.year,
    journal: seed.journal,
    status: seed.status,
    verified_via: seed.verifiedVia,
    metadata_match: seed.metadataMatch ?? null,
    retraction_note: seed.retractionNote ?? null,
    checked_at: CHECKED_AT,
  };
  const base = referenceViewFromReference(reference, seed.number);
  return {
    ...base,
    draftPage: seed.draftPage,
    listSubtitle: seed.listSubtitle ?? base.listSubtitle,
    description: seed.description ?? base.description,
    comparisonHeading: seed.comparisonHeading ?? base.comparisonHeading,
    comparisonRows: seed.comparisonRows ?? base.comparisonRows,
    replacement: seed.replacement ?? null,
  };
}

const MATCH_EXACT: MetadataMatch = {
  title: 0.98,
  authors: 0.96,
  journal: 0.94,
  year_match: true,
};

export const DEMO_REFERENCE_VIEWS: ReferenceView[] = [
  demoReference({
    number: 7,
    doi: "10.5555/telisik.2023.112",
    title: "Sensor Salinitas Tambak",
    authors: "Wijaya et al.",
    year: 2023,
    journal: "Jurnal Akuakultur Terapan",
    status: "problem",
    verifiedVia: "crossref",
    retractionNote: "Retracted (18 Agu 2024)",
    draftPage: 19,
    listSubtitle: "Ditarik penerbit · Crossref / Retraction Watch",
    description:
      "Artikel ini ditemukan di Crossref, tetapi berstatus sudah ditarik oleh penerbit. Sistem tidak menuduh penulis; sebaiknya diganti dengan rujukan aktif.",
    comparisonHeading: "Catatan Crossref",
    comparisonRows: [
      {
        label: "Status",
        draft: "Dikutip sebagai rujukan utama",
        source: "Retracted (18 Agu 2024)",
        tone: "error",
      },
      {
        label: "DOI",
        draft: "10.5555/telisik.2023.112",
        source: "Cocok (Retraction Watch)",
        tone: "success",
      },
    ],
    replacement: {
      title: "Santoso & Hidayat (2024) — Monitoring Salinitas Tambak Udang",
      doi: "10.5555/telisik.2024.1315",
      verifiedVia: "crossref",
    },
  }),
  demoReference({
    number: 9,
    doi: "10.5555/telisik.2022.21",
    title: "Nomor DOI milik artikel lain",
    authors: "Rahman",
    year: 2022,
    journal: "Jurnal Perikanan Nusantara",
    status: "review",
    verifiedVia: null,
    metadataMatch: { title: 0.42, authors: 0.3, journal: 0.2, year_match: false },
    draftPage: 17,
    listSubtitle: "Judul & penulis tidak cocok dengan data DOI",
  }),
  demoReference({
    number: 12,
    doi: null,
    title: "Prosiding Lokal",
    authors: "Nugroho",
    year: 2021,
    journal: "Seminar Nasional Akuakultur",
    status: "review",
    verifiedVia: null,
    draftPage: 15,
    listSubtitle: "Belum ditemukan di 3 sumber terbuka",
    description:
      "Artikel ini belum ditemukan di tiga sumber terbuka. Status ini indikatif dan bukan tuduhan; periksa kembali metadata rujukan.",
  }),
  demoReference({
    number: 4,
    doi: "10.5555/telisik.2024.04",
    title: "Jurnal Akuakultur RI",
    authors: "Pratama & Sari",
    year: 2024,
    journal: "Jurnal Akuakultur RI",
    status: "verified",
    verifiedVia: "doaj",
    draftPage: 12,
    listSubtitle: "Lolos lewat DOAJ (sumber ke-3)",
    description:
      "Metadata artikel cocok dengan data DOAJ setelah dua sumber sebelumnya tidak menemukan artikel.",
  }),
  demoReference({
    number: 1,
    doi: "10.5555/telisik.2024.01",
    title: "Low-Power IoT Water Monitoring",
    authors: "Chen et al.",
    year: 2024,
    journal: "Journal of Sensor Networks",
    status: "verified",
    verifiedVia: "crossref",
    metadataMatch: MATCH_EXACT,
    draftPage: 18,
    listSubtitle: "Cocok di Crossref · DOI 10.5555/telisik.2024.01",
  }),
  demoReference({
    number: 2,
    doi: "10.5555/telisik.2021.412",
    title: "Water Quality IoT Mesh",
    authors: "Wijaya, B. et al.",
    year: 2021,
    journal: "Jurnal Teknologi Perairan",
    status: "verified",
    verifiedVia: "openalex",
    metadataMatch: MATCH_EXACT,
    draftPage: 18,
  }),
  demoReference({
    number: 3,
    doi: null,
    title: "Sensor Kualitas Air Tambak",
    authors: "Pratama, A. & Sari, D.",
    year: 2023,
    journal: "Jurnal Ilmu Kelautan Tropis",
    status: "verified",
    verifiedVia: "doaj",
    draftPage: 19,
  }),
  demoReference({
    number: 5,
    doi: "10.5555/telisik.2020.05",
    title: "Pemantauan Kualitas Air",
    authors: "Lestari",
    year: 2020,
    journal: "Jurnal Lingkungan Pesisir",
    status: "verified",
    verifiedVia: "crossref",
    metadataMatch: MATCH_EXACT,
    draftPage: 12,
  }),
  demoReference({
    number: 6,
    doi: "10.5555/telisik.2023.06",
    title: "Sistem Akuakultur Cerdas",
    authors: "Hidayat",
    year: 2023,
    journal: "Jurnal Teknologi Budidaya",
    status: "verified",
    verifiedVia: "openalex",
    metadataMatch: MATCH_EXACT,
    draftPage: 13,
  }),
  demoReference({
    number: 8,
    doi: "10.5555/telisik.2022.08",
    title: "Kalibrasi Sensor Salinitas",
    authors: "Santoso",
    year: 2022,
    journal: "Jurnal Instrumen Perairan",
    status: "verified",
    verifiedVia: "crossref",
    metadataMatch: MATCH_EXACT,
    draftPage: 14,
  }),
  demoReference({
    number: 10,
    doi: "10.5555/telisik.2021.10",
    title: "Analisis Kualitas Air",
    authors: "Putri",
    year: 2021,
    journal: "Jurnal Ekologi Perairan",
    status: "verified",
    verifiedVia: "crossref",
    metadataMatch: MATCH_EXACT,
    draftPage: 15,
  }),
  demoReference({
    number: 11,
    doi: "10.5555/telisik.2020.11",
    title: "Teknologi Sensor Akuakultur",
    authors: "Nugroho",
    year: 2020,
    journal: "Jurnal Rekayasa Perairan",
    status: "verified",
    verifiedVia: "openalex",
    metadataMatch: MATCH_EXACT,
    draftPage: 16,
  }),
  demoReference({
    number: 13,
    doi: "10.5555/telisik.2023.13",
    title: "Pemantauan Tambak Berkelanjutan",
    authors: "Maharani",
    year: 2023,
    journal: "Jurnal Akuakultur Berkelanjutan",
    status: "verified",
    verifiedVia: "doaj",
    draftPage: 16,
  }),
  demoReference({
    number: 14,
    doi: "10.5555/telisik.2020.14",
    title: "Konservasi Pesisir",
    authors: "Lestari",
    year: 2020,
    journal: "Jurnal Lingkungan Pesisir",
    status: "verified",
    verifiedVia: "crossref",
    metadataMatch: MATCH_EXACT,
    draftPage: 17,
  }),
  demoReference({
    number: 15,
    doi: "10.5555/telisik.2024.15",
    title: "Sensor Oksigen Terlarut",
    authors: "Kurniawan",
    year: 2024,
    journal: "Jurnal Instrumen Perairan",
    status: "verified",
    verifiedVia: "openalex",
    metadataMatch: MATCH_EXACT,
    draftPage: 17,
  }),
];

export const DEMO_REFERENCE_COUNTS = countsFromViews(DEMO_REFERENCE_VIEWS);

function attempt(
  source: VerificationSource,
  found: boolean,
  overrides: Partial<VerificationAttempt> = {},
): VerificationAttempt {
  return {
    source,
    query: "10.5555/telisik",
    found,
    http_status: found ? 200 : 404,
    latency_ms: 280,
    error_code: null,
    created_at: ATTEMPT_TIME,
    ...overrides,
  };
}

function attemptsForView(view: ReferenceView): VerificationAttempt[] {
  const number = view.number;
  if (number === 7) {
    return [attempt("crossref", true, { created_at: "2026-12-12T13:01:00Z" })];
  }
  if (number === 9) {
    return [attempt("crossref", true, { created_at: "2026-12-12T13:01:10Z" })];
  }
  if (number === 12) {
    return [
      attempt("crossref", false, { created_at: "2026-12-12T13:01:20Z" }),
      attempt("openalex", false, { http_status: 200 }),
      attempt("doaj", false, { created_at: "2026-12-12T13:01:22Z" }),
    ];
  }
  if (number === 4 || number === 3) {
    return [
      attempt("crossref", false, { created_at: "2026-12-12T13:01:30Z" }),
      attempt("openalex", false, { http_status: 200 }),
      attempt("doaj", true, { created_at: "2026-12-12T13:01:34Z" }),
    ];
  }
  if (view.reference.verified_via === "openalex") {
    return [
      attempt("crossref", false, { created_at: "2026-12-12T13:01:40Z" }),
      attempt("openalex", true, { created_at: "2026-12-12T13:01:42Z" }),
    ];
  }
  if (view.reference.verified_via === "doaj") {
    return [
      attempt("crossref", false, { created_at: "2026-12-12T13:01:50Z" }),
      attempt("openalex", false, { http_status: 200 }),
      attempt("doaj", true, { created_at: "2026-12-12T13:01:54Z" }),
    ];
  }
  return [attempt("crossref", true, { created_at: "2026-12-12T13:02:00Z" })];
}

export const DEMO_ATTEMPTS_BY_REFERENCE: Record<string, VerificationAttempt[]> =
  Object.fromEntries(
    DEMO_REFERENCE_VIEWS.map((view) => [
      view.reference.id,
      attemptsForView(view),
    ]),
  );

/** Kegagalan lengkap tiga sumber untuk skenario layanan tidak terjangkau. */
export const DEMO_OUTAGE_ATTEMPTS: VerificationAttempt[] = [
  {
    source: "crossref",
    query: "10.5555/telisik.2024.01",
    found: false,
    http_status: 504,
    latency_ms: 12000,
    error_code: "UPSTREAM_TIMEOUT",
    created_at: "2026-12-12T13:06:00Z",
  },
  {
    source: "openalex",
    query: "10.5555/telisik.2024.01",
    found: false,
    http_status: 429,
    latency_ms: 340,
    error_code: "UPSTREAM_RATE_LIMITED",
    created_at: "2026-12-12T13:06:30Z",
  },
  {
    source: "doaj",
    query: "10.5555/telisik.2024.01",
    found: false,
    http_status: null,
    latency_ms: null,
    error_code: "UPSTREAM_UNAVAILABLE",
    created_at: "2026-12-12T13:07:00Z",
  },
];

/** Percobaan normal untuk uji deteksi gangguan: satu sumber menemukan artikel. */
export const DEMO_NORMAL_OUTAGE_ATTEMPTS: VerificationAttempt[] = [
  attempt("crossref", true, { created_at: "2026-12-12T13:01:10Z" }),
];

export const DEMO_MEASUREMENT_SUMMARY: MeasurementSummary = {
  title: "Ringkasan Ukuran Berkas (Word · Pasti)",
  pagesLabel: "19 dari 20 halaman",
  available: true,
  cards: [
    {
      key: "margin",
      label: "Margin",
      value: "3-2-2-2 cm",
      detail: "Cocok",
      tone: "success",
    },
    {
      key: "font",
      label: "Huruf",
      value: "Times 12pt",
      detail: "Cocok",
      tone: "success",
    },
    {
      key: "spacing",
      label: "Spasi",
      value: "1.15",
      detail: "harus 1.5",
      tone: "warning",
      detailStyle: "paren",
    },
    {
      key: "pages",
      label: "Halaman",
      value: "19 / 20",
      detail: "Aman",
      tone: "success",
    },
  ],
  note: null,
};

export const DEMO_FINDING_BY_ID: Record<string, FindingView> = Object.fromEntries(
  DEMO_FINDINGS.map((finding) => [finding.id, finding]),
);

export const DEMO_REFERENCE_BY_ID: Record<string, ReferenceView> =
  Object.fromEntries(
    DEMO_REFERENCE_VIEWS.map((view) => [view.reference.id, view]),
  );
