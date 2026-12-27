# Telisik

> Asisten Kepatuhan dan Keaslian Proposal berbasis AI Agent.

Telisik membantu peneliti pemula memeriksa proposal terhadap panduan resmi. Sistem mengukur format langsung dari berkas, memeriksa konsistensi angka, melakukan lintas-cek sitasi dua arah, memverifikasi setiap daftar pustaka ke beberapa sumber terbuka, lalu mengeksekusi perbaikan dan menampilkan perbedaannya. Setiap tindakan permanen menunggu persetujuan manusia — Telisik bukan chatbot.

Dibangun untuk **Tech League 2026 — Software Development Competition** (GDG on Campus IPB University).

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB) ![Node 20+](https://img.shields.io/badge/node-20%2B-339933) ![PostgreSQL 15](https://img.shields.io/badge/postgresql-15-4169E1) ![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688) ![Next.js](https://img.shields.io/badge/frontend-Next.js-000000)

![Tampilan Beranda Telisik](referensi-ui/07-beranda_daftar_proyek_tenggat.png)

## Fitur

- **Pengukuran berkas asli** — margin, jenis/ukuran huruf, dan spasi dibaca langsung dari DOCX (pasti) dan PDF (perkiraan, ditandai).
- **Pemeriksaan kepatuhan & konsistensi** — aturan panduan, lintas-cek sitasi dua arah, anggaran/durasi/anggota/judul.
- **Verifikasi referensi berlapis** — rantai Crossref → OpenAlex → DOAJ, kecocokan metadata, deteksi penarikan artikel. Tiga status referensi dipakai konsisten: `verified` (terverifikasi), `review` (perlu ditinjau), dan `problem` (bermasalah); "perlu ditinjau" bukan vonis.
- **Perbaikan tereksekusi + Persetujuan Final** — perbaikan disimpan sebagai berkas versi baru tanpa menimpa asli; peneliti memvalidasi tiap temuan dan mengotorisasi pengiriman paket melalui satu Persetujuan Final. Tidak ada tindakan permanen atau pengiriman sebelum persetujuan lengkap.
- **Memori versi & pemantauan pascapengajuan** — progres temuan antarversi, riwayat audit, peringatan bila artikel kemudian ditarik penerbit, dan tautan baca-saja untuk tamu tanpa login.

## Tech Stack

| Lapisan | Teknologi |
|---|---|
| Backend | FastAPI (Python 3.11), LangGraph |
| Frontend | Next.js (React, TypeScript) |
| Basis data | PostgreSQL 15 via Supabase |
| Dokumen & pencocokan | pdfplumber, python-docx, rapidfuzz |
| Deployment | Vercel (frontend), Railway (backend) |

## Quick Start

Prasyarat: Python 3.11, Node.js 20 LTS, `uv`, npm, PostgreSQL 15 (atau Supabase), Git.

```bash
git clone https://github.com/cipherbytea-dot/tech-league.git
cd tech-league
cp backend/.env.example backend/.env && cp frontend/.env.example frontend/.env   # isi nilai, termasuk DEMO_PASSWORD minimal 8 karakter
make setup       # uv sync (backend) + npm ci (frontend)
make seed-demo   # migrasi + muat akun, proyek, run, dan event demo sintetis
make dev         # backend :8000, frontend :3000
```

Buka `http://localhost:3000` dan masuk memakai akun demo di bawah. `make seed` memeriksa katalog fixtures sintetis, sedangkan `make fixtures` membangkitkan ulang fixtures tersebut. Perintah lengkap dan jebakan umum: `AGENTS.md` §2; status dan keputusan lingkup aktif: `Revisi_PLAN.md`.

## Variabel Lingkungan

Salin `.env.example` di `backend/` dan `frontend/` menjadi `.env`, lalu isi. Berkas `.env` tidak ikut di-commit. Daftar lengkap beserta komentar ada di kedua berkas contoh tersebut; variabel utama:

| Variabel | Fungsi |
|---|---|
| `APP_ENV` | Lingkungan backend: `development`, `test`, atau `production` |
| `DATABASE_URL` | String koneksi basis data (SQLite lokal untuk pengembangan atau PostgreSQL/Supabase) |
| `JWT_SECRET` | Kunci penandatangan JWT; wajib diganti di luar pengembangan |
| `CORS_ORIGINS` | Origin frontend yang diizinkan, dipisah koma |
| `DEMO_PASSWORD` | Kata sandi akun demo `peneliti@telisik.example` (minimal 8 karakter) |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS` | Penyedia model AI; kosongkan kunci untuk fallback deterministik |
| `LLM_DATA_POLICY` | `synthetic_only` (data dummy) atau `no_training` (penyedia berbayar) |
| `CROSSREF_MAILTO`, `OPENALEX_MAILTO` | Surel kontak untuk layanan metadata terbuka |
| `OPENALEX_API_KEY` | Opsional; menaikkan batas permintaan OpenAlex |
| `DATA_RETENTION_DAYS` | Masa simpan data sebelum hapus otomatis (default 7) |
| `MAX_UPLOAD_MB` | Ukuran maksimum unggahan berkas (default 10) |
| `FRONTEND_URL` / `PUBLIC_APP_URL` | URL frontend untuk tautan surel pemulihan dan tautan baca-saja |
| `EMAIL_TEST_MODE` | `true` menahan pengiriman surel sungguhan ke kotak uji |
| `NEXT_PUBLIC_API_URL` | URL backend yang dipanggil frontend |
| `NEXT_PUBLIC_TRACKING_DEMO` | `1` memakai data demo sintetis di layar aplikasi; login tetap wajib |
| `NEXT_PUBLIC_DEMO_ACCOUNTS` | Opsional; JSON akun demo untuk tombol "Set Akun" di form masuk |

### Konfigurasi dan diagnosa model AI

Isi `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, dan `LLM_TIMEOUT_SECONDS` di `backend/.env`. Bila kunci kosong, agen berjalan dengan fallback deterministik dan UI menampilkan badge "Mode tanpa model AI". Jangan menaruh kunci asli di berkas yang ikut di-commit.

Panggilan model memakai batas baca `LLM_TIMEOUT_SECONDS`, timeout koneksi maksimum 5 detik yang gagal cepat, dan maksimal 2 percobaan dengan jeda retry 1 detik. Arti kode galat:

| Kode | Arti |
|---|---|
| `UPSTREAM_TIMEOUT` | Endpoint tidak menjawab dalam batas waktu |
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
| Surel Demo | `peneliti@telisik.example` |
| Kata Sandi Demo | nilai `DEMO_PASSWORD` di `backend/.env` (minimal 8 karakter; tidak masuk repo) |
| Tamu | tautan baca-saja `/share/{token}` tanpa login |

Seluruh data demo sintetis; mode uji surel (`EMAIL_TEST_MODE=true`) menahan pengiriman ke kotak uji milik tim.

## Alur Penggunaan

1. Masuk dengan akun demo → Beranda menampilkan proyek, skor kesiapan, dan status terakhir.
2. **Buat Proyek**: pilih jenis proposal, beri nama, setujui pemrosesan data secara eksplisit, unggah panduan + draf proposal.
3. Tulis tujuan dengan bahasa biasa, misalnya: *"Periksa proposal saya terhadap panduan ini. Pastikan semua pustaka saya nyata dan masih valid. Saya mau kirim lusa."*
4. **Ruang Kerja**: rencana kerja agen, temuan dengan halaman bukti dan tingkat keyakinan, rantai verifikasi referensi, skor kesiapan, serta usulan perbaikan.
5. **Persetujuan Final**: peneliti memvalidasi perbaikan per temuan, melihat bukti/keyakinan, lalu mengotorisasi pengiriman paket melalui gerbang persetujuan.
6. **Riwayat**: jejak audit, progres antarversi, perbandingan versi, dan pengelolaan tautan baca-saja.

## Dokumen Lanjutan

- [`PONDASI_PROYEK.md`](PONDASI_PROYEK.md) — blueprint lengkap: masalah, kriteria penilaian, privasi, tolok ukur, roadmap.
- [`AGENTS.md`](AGENTS.md) — aturan kerja, perintah build/test, konvensi agen, sinkronisasi GitHub.
- [`Revisi_PLAN.md`](Revisi_PLAN.md) — status subfase aktif, keputusan baru, log audit, dan sinkronisasi GitHub.
- [`PLAN.md`](PLAN.md) — dokumen referensi historis: fase & subfase, log keputusan, urutan pemotongan lingkup.
- [`DESIGN.md`](DESIGN.md) + [`referensi-ui/`](referensi-ui/) — sistem desain antarmuka dan 32 render layar historis.
- [`docs/KONTRAK_API.md`](docs/KONTRAK_API.md) — kontrak API, skema basis data, dua belas alat, dan semantik gerbang persetujuan.
- [`docs/AI_USAGE.md`](docs/AI_USAGE.md) — catatan pemakaian asisten AI.
- [`docs/LISENSI_DEPENDENSI.md`](docs/LISENSI_DEPENDENSI.md) — inventaris lisensi dependensi.
- [`frontend/README.md`](frontend/README.md) — catatan teknis frontend: rute, variabel lingkungan, uji, dan header keamanan.

## Lisensi dan Acknowledgments

Hak kekayaan intelektual dipegang tim sampai lisensi terbuka ditentukan setelah kompetisi (ketentuan lomba Bagian 13.3).

- [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) — verifikasi metadata artikel.
- [Retraction Watch via Crossref](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) — data penarikan artikel, dengan atribusi.
- OpenAlex dan DOAJ — sumber metadata terbuka pelengkap, khususnya jurnal Indonesia.
- Google Developer Group on Campus IPB University — penyelenggara Tech League 2026.

> Penafian: hasil Telisik adalah alat bantu pemeriksaan awal, bukan keputusan resmi lembaga pemberi proposal atau kampus.
