import type { StatusTone } from "@/lib/tracking/labels";

export type WorkbenchStatusKey = "terverifikasi" | "ditinjau" | "bermasalah";

export interface WorkbenchEntry {
  title: string;
  meta: string;
  statusLabel: string;
  tone: StatusTone;
  source: string;
  score: string;
  note: string;
}

export interface WorkbenchPanel {
  key: WorkbenchStatusKey;
  tabLabel: string;
  tone: StatusTone;
  summary: string;
  entries: readonly WorkbenchEntry[];
}

export const WORKBENCH_PANELS: readonly WorkbenchPanel[] = [
  {
    key: "terverifikasi",
    tabLabel: "Terverifikasi",
    tone: "success",
    summary: "Ditemukan di salah satu sumber dan metadata cocok.",
    entries: [
      {
        title:
          "Transformasi Digital UMKM Pedesaan di Jawa Barat melalui Pendampingan Berkelanjutan",
        meta: "Hidayat, R., & Lestari, S. (2024). Jurnal Ekonomi Terapan, 12(2), 114–129.",
        statusLabel: "Terverifikasi",
        tone: "success",
        source: "Crossref",
        score: "Skor cocok 98%",
        note: "Judul, penulis pertama, tahun, dan DOI identik dengan metadata penerbit.",
      },
      {
        title:
          "Optimasi Pengolahan Limbah Organik Pasar Tradisional Menggunakan Larva Black Soldier Fly",
        meta: "Wibowo, A., Nugroho, D., & Putri, M. (2023). Rekayasa Lingkungan Indonesia, 8(1), 45–58.",
        statusLabel: "Terverifikasi",
        tone: "success",
        source: "OpenAlex & DOAJ",
        score: "Skor cocok 95%",
        note: "Terindeks aktif pada kedua basis data tanpa catatan koreksi atau penarikan.",
      },
    ],
  },
  {
    key: "ditinjau",
    tabLabel: "Perlu ditinjau",
    tone: "warning",
    summary:
      "Tidak ditemukan di semua sumber, atau metadata tidak cocok. Belum tentu palsu.",
    entries: [
      {
        title:
          "Model Ketahanan Pangan Rumah Tangga pada Wilayah Rawan Kekeringan",
        meta: "Santoso, B., & Rahma, N. (2022). Prosiding Seminar Nasional Pertanian, 4(1), 210–218.",
        statusLabel: "Perlu ditinjau",
        tone: "warning",
        source: "Crossref",
        score: "Skor cocok 68%",
        note: "Tahun terbit berbeda dengan catatan penerbit (2021). Periksa kembali halaman bukti PDF.",
      },
      {
        title:
          "Evaluasi Literasi Numerasi Siswa Sekolah Dasar di Kabupaten Kuningan",
        meta: "Fauzi, H. (2023). Jurnal Pendidikan Dasar Nusantara, 9(3), 87–96.",
        statusLabel: "Perlu ditinjau",
        tone: "warning",
        source: "OpenAlex",
        score: "Skor cocok 61%",
        note: "Urutan nama penulis kedua tidak tercantum di draf. Pastikan kelengkapan daftar pengarang.",
      },
    ],
  },
  {
    key: "bermasalah",
    tabLabel: "Bermasalah",
    tone: "error",
    summary: "Ditemukan, tetapi sudah ditarik oleh penerbit.",
    entries: [
      {
        title:
          "Peningkatan Stabilitas Termal Biofuel Berbasis Minyak Jelantah dengan Katalis Komposit",
        meta: "Pratama, Y., & Kusuma, T. (2021). Energi Terbarukan Asia, 15(4), 302–315.",
        statusLabel: "Bermasalah",
        tone: "error",
        source: "Crossref",
        score: "Pemberitahuan ditarik",
        note: "Tercatat pemberitahuan retraction dari penerbit pada Maret 2023. Disarankan mengganti rujukan.",
      },
    ],
  },
];
