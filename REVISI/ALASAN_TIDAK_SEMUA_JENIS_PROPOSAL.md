# Alasan Tidak Semua 10 Jenis Proposal Diintegrasikan

**Tanggal**: 17 Desember 2026  
**Keputusan**: Hanya 3 jenis (Penelitian, Pengabdian Masyarakat, Pendidikan)  
**Referensi**: `INOVASI, JENIS PROPOSAL.md` (10 jenis), `PONDASI_PROYEK.md` §160-166

---

## Ringkasan Keputusan

| Kategori | Jenis Proposal | Status | Alasan Utama |
|---|---|---|---|
| **DIINTEGRASIKAN (3)** | Penelitian | ✅ Core | Sudah dibangun, pelanggan utama |
| | Pengabdian Masyarakat | ✅ Tambah | LPPM sama, struktur akademik mirip, alat 100% reusable |
| | Pendidikan | ✅ Tambah | Akademik formal, cek format+angka+struktur, sitasi opsional |
| **DITOLAK (7)** | Kegiatan | ❌ | Domain event/acara, cek izin & konsumsi |
| | Proyek | ❌ | Domain engineering, cek RAB teknis & Gantt |
| | Pengajuan Dana | ❌ | Kategori induk, bukan tipe cek spesifik |
| | Bisnis | ❌ | Domain startup, cek model bisnis & ROI |
| | Sponsorship | ❌ | Domain marketing, cek branding & deliverables |
| | Kerja Sama | ❌ | Domain legal, cek MoU & IPR |
| | Pembangunan | ❌ | Domain sipil, cek IMB & AMDAL |

---

## Alasan Teknis (Arsitektur & Alat)

### 1. Alat Telisik Dirancang untuk Naskah Akademik Formal

| Alat | Fungsi | Butuh Naskah Akademik? |
|---|---|---|
| `measure_format` | Margin, huruf, spasi, halaman | ✅ Ya (DOCX/PDF formal) |
| `build_checklist` | Ekstrak tabel aturan dari panduan | ✅ Ya (panduan LPPM berupa tabel) |
| `check_compliance` | Uji draf vs aturan | ✅ Ya (aturan terstruktur) |
| `crosscheck_citations` | Kutipan ↔ pustaka 2 arah | ✅ Ya (hanya yg pakai sitasi) |
| `check_numbers` | Angka: anggaran, durasi, anggota, judul | ✅ Ya (semua punya angka) |
| `query_crossref/openalex/doaj` | Verifikasi metadata referensi | ⚠️ Hanya penelitian & pengabdian |
| `find_replacement` | Cari referensi pengganti terverifikasi | ⚠️ Hanya penelitian & pengabdian |

**Kesimpulan**: 6 dari 12 alat **hanya bermakna** untuk naskah dengan sitasi akademik. 7 jenis ditolak tidak punya sitasi akademik standar.

### 2. Ruleset Engine: Satu Ruleset per Skema per Jenis

- Setiap jenjang butuh **tabel aturan eksplisit** di panduan resmi (LPPM/Kemenristek)
- 7 jenis ditolak **tidak punya panduan LPPM standar** dengan tabel aturan yang bisa diparsing
- Membuat ruleset untuk tiap jenis = **7 ruleset baru** = 3-4 minggu kerja (melewati tenggat 6 Jan)

### 3. Verifikasi Referensi: Hanya Crossref/OpenAlex/DOAJ

- 3 sumber metadata **hanya cakup publikasi ilmiah** (jurnal, proceeding, buku akademik)
- Jenis ditolak (bisnis, proyek, kegiatan) rujukannya: **website, undang-undang, kontrak, surat izin** — tidak ada di Crossref
- Memaksa verifikasi = **false negative massal**, merusak kepercayaan pengguna

---

## Alasan Bisnis (Pelanggan & Nilai)

### Pelanggan Utama Telisik (dari `PONDASI_PROYEK.md` §84)

> "Peneliti pemula, yaitu dosen muda atau mahasiswa pascasarjana yang menyiapkan **satu proposal hibah penelitian pemula**"

**Realita dosen muda Indonesia (BAN-PT/LPPM)**:
- Wajib: **Penelitian** (hibah riset pemula, PDP, PRN, dll)
- Wajib: **Pengabdian Masyarakat** (PKM, PNBP, hibah kemitraan)
- Sering: **Pendidikan** (hibah pengembangan kurikulum, MBKM, Merdeka Belajar)

**Tidak wajib/sering**: Kegiatan, Proyek, Bisnis, Sponsorship, Kerja Sama, Pembangunan

### ROI Pengembangan

| Jenis | Estimasi Dev | Nilai untuk Pelanggan | ROI |
|---|---|---|---|
| Pengabdian | 0.5 mgg | Sangat tinggi (wajib dosen) | **Tinggi** |
| Pendidikan | 1.5 mgg | Sedang-tinggi (banyak skema) | **Sedang** |
| Kegiatan | 2 mgg | Rendah (bukan tugas dosen) | **Rendah** |
| Proyek | 3 mgg | Rendah (domain beda) | **Rendah** |
| Bisnis/Sponsor/Kerja Sama/Pembangunan | 4+ mgg | Hampir nol | **Negatif** |

---

## Batasan Teknis yang Dijelaskan di `PONDASI_PROYEK.md`

§160-166 (Batasan Ruang Lingkup) sudah menetapkan:
- Hanya **satu skema hibah per proyek** → diperluas jadi **3 jenis proposal akademik**
- Hanya **bahasa Indonesia**
- Hanya **satu gaya sitasi per pemeriksaan** → Pendidikan: sitasi opsional
- **Tidak menilai kelayakan ilmiah substansi** → juga tidak menilai kelayakan teknis/bisnis/hukum
- **Pengukuran format pasti hanya DOCX** → berlaku sama untuk 3 jenis

---

## Keputusan Final

**Hanya 3 jenis proposal akademik formal** yang:
1. Dikelola LPPM/lembaga serupa
2. Punya panduan dengan tabel aturan terstruktur
3. Pakai sitasi akademik (kecuali Pendidikan: opsional)
4. Butuh cek format, angka, konsistensi, keaslian referensi
5. Pelanggan **sama** (dosen muda/mahasiswa pasca)

7 jenis lain **di luar domain** Telisik. Bisa jadi produk terpisah di masa depan (Roadmap Pascakompetisi §609-622 Fase 1-2).

---

## File Terkait di Folder Ini

- `BAHAN ATURAN TENTANG PROPOSAL.md` — Referensi hukum (tidak dieksekusi agen)
- `INOVASI, JENIS PROPOSAL.md` — Daftar 10 jenis (hanya 3 dipakai)
- `ALASAN_TIDAK_SEMUA_JENIS_PROPOSAL.md` — File ini
