# Telisik

> Asisten Kepatuhan dan Keaslian Proposal berbasis AI Agent.

Telisik membantu peneliti pemula memeriksa proposal terhadap panduan resmi. Sistem mengukur format langsung dari berkas, memeriksa konsistensi angka, melakukan lintas-cek sitasi dua arah, memverifikasi setiap daftar pustaka ke beberapa sumber terbuka, lalu mengeksekusi perbaikan dan menampilkan perbedaannya. Revisi selalu ditulis sebagai berkas baru tanpa menimpa asli; Peninjauan Hasil dicatat otomatis atas nama pemilik dengan jejak audit `auto`, dan paket final dikirim setelah revisi siap. Ruang Kerja berbentuk percakapan dengan agen yang bekerja memakai alat, bukan sekadar chatbot.

Dibangun untuk **Tech League 2026 — Software Development Competition** (GDG on Campus IPB University).

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB) ![Node 20+](https://img.shields.io/badge/node-20%2B-339933) ![PostgreSQL 15](https://img.shields.io/badge/postgresql-15-4169E1) ![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688) ![Next.js](https://img.shields.io/badge/frontend-Next.js-000000)

![Tampilan Beranda Telisik](referensi-ui/07-beranda_daftar_proyek_tenggat.png)

## Fitur

- **Pengukuran berkas asli** — margin, jenis/ukuran huruf, dan spasi dibaca langsung dari DOCX (pasti) dan PDF (perkiraan, ditandai).
- **Pemeriksaan kepatuhan & konsistensi** — aturan panduan, lintas-cek sitasi dua arah, anggaran/durasi/anggota/judul.
- **Verifikasi referensi berlapis** — rantai Crossref → OpenAlex → DOAJ, kecocokan metadata, deteksi penarikan artikel. "Perlu Ditinjau" tidak sama dengan palsu.
- **Perbaikan tereksekusi + jejak audit** — perbaikan disimpan sebagai berkas versi baru tanpa menimpa asli; Peninjauan Hasil diputuskan otomatis atas nama pemilik dengan audit `auto`.
- **Memori versi & pemantauan pascapengajuan** — progres temuan v1→v3, pelacak tenggat, peringatan bila artikel kemudian ditarik penerbit.

## Tech Stack

| Lapisan | Teknologi |
|---|---|
| Backend | FastAPI (Python 3.11), LangGraph |
| Frontend | Next.js (React, TypeScript) |
| Basis data | PostgreSQL 15 via Supabase |
| Dokumen & pencocokan | pdfplumber, python-docx, rapidfuzz |
| Deployment | Vercel (frontend), Railway (backend) |

## Quick Start

### Windows (otomatis)

Tidak perlu memasang Python, Node.js, atau `uv` lebih dulu. Di Windows 10/11 x64/ARM64, jalankan dari root repo:

```powershell
start-windows.cmd
```

Skrip memeriksa dan memasang prasyarat yang belum ada secara portabel tanpa hak admin (ke `%LOCALAPPDATA%\Telisik`), menyiapkan `.env` tanpa menimpa nilai yang sudah ada, membuat `.venv` dan `node_modules` yang cocok dengan Windows, lalu memakai SQLite lokal (`backend/.local/telisik.db`) dengan data demo. Kredensial demo dibuat otomatis; kata sandi ada di `backend/.env` (`DEMO_PASSWORD`), dengan akun `peneliti@telisik.example`. Log server ditulis ke `.local/logs/`. Tekan `Ctrl+C` untuk menghentikan kedua server.

Perintah lain:

| Perintah | Kegunaan |
|---|---|
| `start-windows.cmd doctor` | Diagnosa prasyarat, `.env`, port, dan paket native tanpa mengubah berkas |
| `start-windows.cmd setup` | Siapkan `.env`, dependensi, migrasi, dan seed demo |
| `start-windows.cmd test` | Jalankan uji backend dan frontend |
| `start-windows.cmd seed` | Muat ulang data demo |

Opsi: `-NoBrowser`, `-Reload` (SQLite; dinonaktifkan otomatis untuk PostgreSQL), `-BackendOnly`, `-FrontendOnly`, dan `-Force` (hanya untuk seed manual ke PostgreSQL/Supabase). Bila `DATABASE_URL` di `backend/.env` mengarah ke PostgreSQL/Supabase, migrasi dan seed otomatis dilewati agar database remote tidak tersentuh.

### POSIX/manual

Prasyarat: Python 3.11, Node.js 20 LTS, `uv`, npm, PostgreSQL 15 (atau Supabase), Git.

```bash
git clone https://github.com/cipherbytea-dot/tech-league.git
cd tech-league
cp backend/.env.example backend/.env && cp frontend/.env.example frontend/.env   # isi nilai
make setup      # uv sync (backend) + npm ci (frontend)
make migrate    # alembic upgrade head
make seed       # muat data dummy
make dev        # backend :8000, frontend :3000
```

Buka `http://localhost:3000` dan masuk memakai akun demo di bawah. Perintah lengkap dan jebakan umum: `AGENTS.md` §2.

Selama `backend/` belum ada (Fase 1), target yang tersedia baru `make fixtures` untuk membangkitkan data uji dan `make seed` untuk memuat serta memeriksa `fixtures/`.

## Variabel Lingkungan

Salin `.env.example` di `backend/` dan `frontend/` menjadi `.env`, lalu isi. Berkas `.env` tidak ikut di-commit.

| Variabel | Fungsi |
|---|---|
| `DATABASE_URL` | String koneksi PostgreSQL |
| `LLM_API_KEY` | Kunci API penyedia model AI |
| `LLM_MODEL` | Nama model AI yang dipakai |
| `LLM_BASE_URL` | Alamat endpoint penyedia model AI |
| `LLM_DATA_POLICY` | `synthetic_only` (data dummy) atau `no_training` (penyedia berbayar) |
| `CROSSREF_MAILTO` | Surel kontak untuk permintaan Crossref |
| `OPENALEX_MAILTO` | Surel kontak untuk permintaan OpenAlex |
| `EMAIL_API_KEY` | Kunci layanan pengiriman surel |
| `EMAIL_FROM` | Alamat pengirim paket pengajuan |
| `DATA_RETENTION_DAYS` | Masa simpan data sebelum hapus otomatis (default 7) |
| `NEXT_PUBLIC_API_URL` | URL backend yang dipanggil frontend (frontend) |

### Konfigurasi dan diagnosa model AI

Isi `LLM_BASE_URL`, `LLM_API_KEY`, dan `LLM_MODEL` di `backend/.env`. Bila kunci kosong, agen berjalan dengan fallback deterministik dan UI menampilkan badge "Mode tanpa model AI". Jangan menaruh kunci asli di berkas yang ikut di-commit.

Panggilan model tidak memakai batas baca. Timeout koneksi maksimum 5 detik yang gagal cepat, health-check startup dibatasi maksimum 5 detik tanpa retry, dan panggilan biasa maksimal 2 percobaan dengan jeda retry 1 detik. Arti kode galat:

| Kode | Arti |
|---|---|
| `UPSTREAM_TIMEOUT` | Koneksi atau health-check melewati batas waktu |
| `UPSTREAM_UNAVAILABLE` | DNS, koneksi, atau layanan 5xx gagal |
| `UPSTREAM_RATE_LIMITED` | Penyedia membatasi permintaan (429) |
| `UPSTREAM_REJECTED` | Endpoint membalas status HTTP non-200 yang tidak di-retry |
| `INVALID_RESPONSE` | Badan respons tidak memuat jawaban yang dapat dibaca |

Sebelum memulai run, uji koneksi dari kontainer backend (tanpa mencetak kunci ke log):

```bash
curl -i "$LLM_BASE_URL/chat/completions" \
  -H "Authorization: Bearer $LLM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"'"$LLM_MODEL"'","messages":[{"role":"user","content":"ping"}],"max_tokens":1}'
```

Saat startup, backend menjalankan satu health-check singkat tanpa retry. Hasilnya dapat dibaca tanpa login di `GET /api/v1/meta/llm` (contoh: `curl -s http://localhost:8000/api/v1/meta/llm`). Endpoint hanya mengembalikan `configured`, `reachable`, `last_error`, dan `checked_at`; tidak pernah prompt, isi respons, atau kunci API.

## Akun Demo

| Atribut | Nilai |
|---|---|
| URL Aplikasi | diisi setelah deployment |
| Surel Demo Pengusul | `pengusul@telisik.example` |
| Surel Demo Peninjau | `peninjau@telisik.example` |
| Kata Sandi Demo | diisi sebelum pengumpulan |

Seluruh data demo sintetis; surel demo dikirim ke kotak uji milik tim.

## Alur Penggunaan

1. Masuk dengan akun demo → Beranda menampilkan proyek, skor kesiapan, dan tenggat.
2. **Buat Proyek**: isi judul dan jenis proposal, setujui pemrosesan data, unggah panduan + draf proposal.
3. **Ruang Kerja**: tulis tujuan dengan bahasa biasa, misalnya: *"Periksa proposal saya terhadap panduan ini. Pastikan semua pustaka saya nyata dan masih valid."* Lalu tekan **Mulai Pemeriksaan**.
4. **Ruang Kerja**: percakapan menampilkan rencana, penalaran, panggilan alat, dan temuan dengan halaman bukti; panel artefak menampilkan temuan, pustaka, rantai verifikasi referensi, dan skor kesiapan. Setelah selesai, ajukan pertanyaan atau minta pemeriksaan ulang lewat percakapan.
5. **Peninjauan Hasil otomatis**: agen memutuskan temuan atas nama pemilik dengan audit `auto`, menulis diff berkas baru, lalu mengirim paket final.
6. **Riwayat**: jejak audit dan progres antarversi.

## Dokumen Lanjutan

- [`PONDASI_PROYEK.md`](PONDASI_PROYEK.md) — blueprint lengkap: masalah, kriteria penilaian, privasi, tolok ukur, roadmap.
- [`AGENTS.md`](AGENTS.md) — aturan kerja, perintah build/test, konvensi agen, sinkronisasi GitHub.
- [`PLAN.md`](PLAN.md) — fase & subfase, status, log keputusan, urutan pemotongan lingkup.
- [`DESIGN.md`](DESIGN.md) + [`referensi-ui/`](referensi-ui/) — sistem desain antarmuka dan 32 render layar.

## Lisensi dan Acknowledgments

Hak kekayaan intelektual dipegang tim sampai lisensi terbuka ditentukan setelah kompetisi (ketentuan lomba Bagian 13.3).

- [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) — verifikasi metadata artikel.
- [Retraction Watch via Crossref](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) — data penarikan artikel, dengan atribusi.
- OpenAlex dan DOAJ — sumber metadata terbuka pelengkap, khususnya jurnal Indonesia.
- Google Developer Group on Campus IPB University — penyelenggara Tech League 2026.

> Penafian: hasil Telisik adalah alat bantu pemeriksaan awal, bukan keputusan resmi lembaga pemberi proposal atau kampus.
