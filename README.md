# Telisik

> Asisten Kepatuhan dan Keaslian Proposal berbasis AI Agent.

Telisik membantu peneliti pemula memeriksa proposal terhadap panduan resmi. Sistem mengukur format langsung dari berkas, memeriksa konsistensi angka, melakukan lintas-cek sitasi dua arah, memverifikasi setiap daftar pustaka ke beberapa sumber terbuka, lalu mengeksekusi perbaikan dan menampilkan perbedaannya. Setiap tindakan permanen menunggu persetujuan manusia — Telisik bukan chatbot.

Dibangun untuk **Tech League 2026 — Software Development Competition** (GDG on Campus IPB University).

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB) ![Node 20+](https://img.shields.io/badge/node-20%2B-339933) ![PostgreSQL 15](https://img.shields.io/badge/postgresql-15-4169E1) ![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688) ![Next.js](https://img.shields.io/badge/frontend-Next.js-000000)

![Tampilan Beranda Telisik](referensi-ui/07-beranda_daftar_proyek_tenggat.png)

## Fitur

- **Pengukuran berkas asli** — margin, jenis/ukuran huruf, dan spasi dibaca langsung dari DOCX (pasti) dan PDF (perkiraan, ditandai).
- **Pemeriksaan kepatuhan & konsistensi** — aturan panduan, lintas-cek sitasi dua arah, anggaran/durasi/anggota/judul.
- **Verifikasi referensi berlapis** — rantai Crossref → OpenAlex → DOAJ, kecocokan metadata, deteksi penarikan artikel. "Perlu Ditinjau" tidak sama dengan palsu.
- **Perbaikan tereksekusi + persetujuan dua peran** — perbaikan disimpan sebagai berkas versi baru tanpa menimpa asli; pengusul memvalidasi, peninjau mengotorisasi.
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
| `LLM_TIMEOUT_SECONDS` | Batas waktu baca panggilan model (default 60 detik) |
| `LLM_DATA_POLICY` | `synthetic_only` (data dummy) atau `no_training` (penyedia berbayar) |
| `CROSSREF_MAILTO` | Surel kontak untuk permintaan Crossref |
| `OPENALEX_MAILTO` | Surel kontak untuk permintaan OpenAlex |
| `EMAIL_API_KEY` | Kunci layanan pengiriman surel |
| `EMAIL_FROM` | Alamat pengirim paket pengajuan |
| `DATA_RETENTION_DAYS` | Masa simpan data sebelum hapus otomatis (default 7) |
| `NEXT_PUBLIC_API_URL` | URL backend yang dipanggil frontend (frontend) |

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

Bila model tersedia, agen juga menambah aturan pelengkap `catatan` dari panduan bertabel, menulis penjelasan singkat (`ai_note`) untuk temuan `catatan`, dan mengisi perkiraan durasi tiap langkah rencana. Semua fitur ini opsional dan jatuh kembali ke jalur deterministik saat model gagal atau tidak dikonfigurasi.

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
2. **Buat Proyek**: pilih skema proposal, beri nama, setujui pemrosesan data, unggah panduan + draf proposal.
3. Tulis tujuan dengan bahasa biasa, misalnya: *"Periksa proposal saya terhadap panduan ini. Pastikan semua pustaka saya nyata dan masih valid. Saya mau kirim lusa."*
4. **Ruang Kerja**: rencana kerja agen, temuan dengan halaman bukti, rantai verifikasi referensi, skor kesiapan.
5. **Gerbang Persetujuan**: pengusul menerima/menolak perbaikan satu per satu, melihat diff berkas, lalu peninjau mengotorisasi pengiriman.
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
