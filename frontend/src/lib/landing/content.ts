import type { StatusTone } from "@/lib/tracking/labels";

export interface LandingNavItem {
  href: string;
  label: string;
}

export interface LandingCheck {
  folio: string;
  title: string;
  summary: string;
}

export interface LandingWorkflowStep {
  folio: string;
  title: string;
  summary: string;
}

export interface LandingBoundary {
  title: string;
  summary: string;
}

export interface ReferenceStatusItem {
  label: string;
  tone: StatusTone;
  description: string;
}

export const LANDING_NAV: readonly LandingNavItem[] = [
  { href: "#pemeriksaan", label: "Pemeriksaan" },
  { href: "#cara-kerja", label: "Cara kerja" },
  { href: "#batas-klaim", label: "Batas klaim" },
];

export const LANDING_FACTS: readonly string[] = [
  "DOCX & PDF",
  "Crossref · OpenAlex · DOAJ",
  "Simpan otomatis 7 hari",
];

export const REFERENCE_STATUSES: readonly ReferenceStatusItem[] = [
  {
    label: "Terverifikasi",
    tone: "success",
    description: "Ditemukan di salah satu sumber dan metadata cocok.",
  },
  {
    label: "Perlu Ditinjau",
    tone: "warning",
    description:
      "Tidak ditemukan di semua sumber, atau metadata tidak cocok. Belum tentu palsu.",
  },
  {
    label: "Bermasalah",
    tone: "error",
    description: "Ditemukan, tetapi sudah ditarik oleh penerbit.",
  },
];

export const LANDING_CHECKS: readonly LandingCheck[] = [
  {
    folio: "01",
    title: "Format dari berkas",
    summary:
      "Margin, jenis dan ukuran huruf, spasi, jumlah halaman, dan penomoran diukur dari DOCX. Pengukuran PDF ditandai sebagai perkiraan.",
  },
  {
    folio: "02",
    title: "Kepatuhan dan konsistensi",
    summary:
      "Aturan panduan diuji terhadap draf, sitasi dilintas-cek dua arah, dan angka anggaran, durasi, anggota, serta judul dibandingkan antarbagian.",
  },
  {
    folio: "03",
    title: "Verifikasi referensi berlapis",
    summary:
      "Pada proposal Penelitian dan Pengabdian, setiap entri pustaka dicari ke Crossref, OpenAlex, lalu DOAJ. Kecocokan metadata dan status penarikan penerbit ikut diperiksa.",
  },
  {
    folio: "04",
    title: "Revisi sebagai berkas baru",
    summary:
      "Temuan format yang dapat diperbaiki secara pasti ditulis sebagai versi baru. Perbedaan versi ditampilkan; berkas asli tidak pernah ditimpa.",
  },
  {
    folio: "05",
    title: "Paket final dan jejak audit",
    summary:
      "Persetujuan Final diputuskan otomatis oleh agen atas nama pemilik proyek dengan jejak audit auto. Paket final dikirim setelah keputusan tercatat.",
  },
];

export const LANDING_WORKFLOW: readonly LandingWorkflowStep[] = [
  {
    folio: "01",
    title: "Unggah panduan dan draf",
    summary:
      "Sertakan panduan resmi serta draf Word atau PDF. Persetujuan pemrosesan data diminta secara eksplisit.",
  },
  {
    folio: "02",
    title: "Agen memeriksa",
    summary:
      "Panduan diubah menjadi aturan terstruktur, lalu draf diukur dan dicocokkan. Setiap temuan membawa kelas penggugur atau catatan, halaman bukti, dan tingkat keyakinan.",
  },
  {
    folio: "03",
    title: "Tinjau temuan dan revisi",
    summary:
      "Baca temuan beserta halaman bukti dari panduan dan draf. Revisi ditulis sebagai berkas baru sehingga versi asli tetap ada.",
  },
  {
    folio: "04",
    title: "Persetujuan Final dan pengiriman",
    summary:
      "Agen memutuskan atas nama pemilik proyek dengan jejak audit auto, lalu paket final dikirim setelah keputusan lengkap.",
  },
];

export const LANDING_BOUNDARIES: readonly LandingBoundary[] = [
  {
    title: "Berkas asli tidak ditimpa",
    summary:
      "Setiap revisi disimpan sebagai berkas terpisah dan perbedaannya ditampilkan untuk ditinjau.",
  },
  {
    title: "Hasil bersifat indikatif",
    summary:
      "Telisik adalah alat bantu pemeriksaan awal, bukan keputusan resmi pemberi dana atau lembaga, dan tidak memvonis plagiat atau pemalsuan.",
  },
  {
    title: "Data dihapus otomatis",
    summary:
      "Draf dan lampiran dihapus 7 hari setelah proyek dibuat, atau dapat dihapus lebih awal melalui halaman Riwayat.",
  },
];
