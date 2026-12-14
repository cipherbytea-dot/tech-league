# LISENSI_DEPENDENSI.md — Telisik

Inventaris lisensi dependensi langsung. Diperbarui 13 Des 2026 untuk subfase 2.1,
2.4, 2.5, dan 2.6. Semua lisensi dicek dari medan `license`/`License-Expression`
paket setelah pemasangan; tidak ada lisensi yang ditebak.

## Frontend

| Paket | Versi | Lisensi | Dipakai untuk |
|---|---|---|---|
| `next` | 16.5.1 | MIT | Kerangka aplikasi, rute, dan font |
| `react` | 19.3.1 | MIT | Antarmuka |
| `react-dom` | 19.3.1 | MIT | Render antarmuka |
| `tailwindcss` | 3.4.19 | MIT | Token dan utilitas desain |
| `autoprefixer` | 10.7.1 | MIT | Prefiks CSS lintas peramban |
| `postcss` | 8.5.35 | MIT | Pengolahan CSS |
| `typescript` | 5.9.3 | Apache-2.0 | Pemeriksaan tipe |
| `eslint` | 9.39.5 | MIT | Pemeriksaan gaya kode |
| `eslint-config-next` | 16.5.1 | MIT | Aturan ESLint Next.js |
| `tsx` | 4.23.15 | MIT | Menjalankan uji TypeScript tanpa build |
| `@types/node` | 20.x | MIT | Tipe Node.js |
| `@types/react` | 19.3.3 | MIT | Tipe React |
| `@types/react-dom` | 19.3.0 | MIT | Tipe React DOM |

## Catatan keputusan versi

- Tailwind CSS dipilih pada jalur v3 karena Tailwind v4 memuat modul ESM lewat
  `require()` yang baru didukung Node 20.19+, sedangkan mesin pengembangan
  memakai Node 20.14.
- Uji memakai `node:test` bawaan Node dengan `tsx`, bukan Vitest 5, karena
  Vitest 5 menuntut Node 22 dan versi sebelumnya membawa temuan audit
  `tinypool`. Dengan jalur ini `npm audit` bersih.
- Lisensi AGPL (misalnya PyMuPDF) tetap dilarang sesuai `AGENTS.md` §5.

## Backend

| Paket | Versi | Lisensi | Dipakai untuk |
|---|---|---|---|
| `python-docx` | 1.2.0 | MIT | Membaca DOCX: bagian, margin, huruf, dan spasi |
| `rapidfuzz` | 3.14.7 | MIT | Pencocokan sitasi dan judul dengan `token_set_ratio` |
| `pdfplumber` | 0.11.11 | MIT | Membaca PDF: kotak teks, huruf, dan baris |
| `pdfminer.six` | 20260107 | MIT | Dependensi pembaca PDF `pdfplumber` (transitif) |
| `pillow` | 13.0.0 | MIT-CMU | Dependensi gambar `pdfplumber` (transitif) |
| `pypdfium2` | 5.15.2 | BSD-3-Clause / Apache-2.0 | Render halaman `pdfplumber` (transitif) |
| `cryptography` | 51.0.1 | Apache-2.0 OR BSD-3-Clause | Enkripsi PDF (transitif `pdfminer.six`) |
| `cffi` | 2.1.1 | MIT-0 | Antarmuka C `cryptography` (transitif) |
| `pycparser` | 3.12 | BSD-3-Clause | Parser C `cffi` (transitif) |
| `charset-normalizer` | 3.5.3 | MIT | Deteksi pengodean teks `pdfplumber` (transitif) |
| `lxml` | 6.2.1 | BSD-3-Clause | Dependensi XML `python-docx` (transitif) |
| `httpx` | 0.29.0 | BSD-3-Clause | Klien Crossref dan OpenAlex |
| `pytest` | 9.2.0 | MIT | Uji backend |
| `pytest-asyncio` | 1.5.0 | Apache-2.0 | Uji fungsi asinkron |
| `ruff` | 0.17.7 | MIT | Pemeriksa gaya dan format Python |
| `fastapi` | 0.168.0 | MIT | Kerangka API dan SSE pelacakan |
| `starlette` | 1.10.0 | BSD-3-Clause | Dependensi inti FastAPI (transitif) |
| `uvicorn` | 0.56.0 | BSD-3-Clause | Server ASGI pengembangan |
| `sqlalchemy` | 2.1.10 | MIT | Model dan sesi basis data |
| `greenlet` | 3.5.6 | MIT AND PSF-2.0 | Dependensi async SQLAlchemy (transitif) |
| `alembic` | 1.20.1 | MIT | Migrasi skema |
| `aiosqlite` | 0.22.1 | MIT | Driver SQLite async untuk dev dan uji |
| `asyncpg` | 0.32.0 | Apache-2.0 | Driver PostgreSQL Supabase |
| `pyjwt` | 2.15.1 | MIT | Token Bearer JWT HS256 |
| `python-dotenv` | 1.2.4 | BSD-3-Clause | Membaca `backend/.env` |
| `pydantic` | 2.14.4 | MIT | Validasi payload API |
| `pydantic-core` | 2.50.5 | MIT | Inti validasi pydantic (transitif) |
| `mako` | 1.4.3 | MIT | Templat migrasi Alembic (transitif) |
| `markupsafe` | 3.0.4 | BSD-3-Clause | Dependensi Mako (transitif) |
| `click` | 8.5.1 | BSD-3-Clause | Antarmuka perintah Alembic/uvicorn (transitif) |

Lisensi `aiosqlite` dibaca dari berkas `LICENSE` paket karena medan metadata
tidak mencantumkannya. Kata sandi memakai `hashlib.scrypt` dari pustaka standar,
jadi tidak ada dependensi hashing tambahan. Tidak ada lisensi AGPL.

`python-docx` dipilih sesuai `PONDASI_PROYEK.md` §Batasan Teknis karena margin
dan spasi DOCX berada di pengaturan bagian, bukan paragraf. `pdfplumber` dipilih
untuk PDF karena berbasis `pdfminer.six` dan tidak menarik pustaka AGPL.
`PyMuPDF` tetap dilarang karena AGPL.
