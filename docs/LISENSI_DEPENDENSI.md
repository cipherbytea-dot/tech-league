# LISENSI_DEPENDENSI.md — Telisik

Inventaris lisensi dependensi langsung. Diperbarui 15 Des 2026 untuk subfase 2.1,
2.4, 2.5, 2.6, dan 2.8. Semua lisensi dicek dari medan `license`/`License-Expression`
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
| `langgraph` | 0.6.11 | MIT | Graf agen dan jeda gerbang (`interrupt`) |
| `langgraph-checkpoint` | 3.0.1 | MIT | Penyimpan state jeda graf (transitif) |
| `langgraph-checkpoint-postgres` | 3.0.5 | MIT | Checkpointer PostgreSQL untuk jeda Persetujuan Final lintas proses |
| `psycopg` | 3.3.10 | LGPL-3.0-only | Driver PostgreSQL untuk checkpointer (transitif) |
| `psycopg-pool` | 3.3.4 | LGPL-3.0-only | Kolam koneksi checkpointer PostgreSQL (transitif) |
| `langgraph-prebuilt` | 0.6.5 | MIT | Utilitas graf siap pakai (transitif) |
| `langgraph-sdk` | 0.2.15 | MIT | Klien runtime graf (transitif) |
| `langchain-core` | 1.9.5 | MIT | Tipe pesan dan abstraksi model (transitif) |
| `langchain-protocol` | 0.0.22 | MIT | Protokol internal `langchain-core` (transitif) |
| `langsmith` | 0.16.12 | MIT | Klien jejak; pelacakan dimatikan paksa di `app/main.py` (transitif) |
| `orjson` | 3.13.0 | MPL-2.0 AND (Apache-2.0 OR MIT) | Serialisasi JSON cepat (transitif) |
| `ormsgpack` | 1.13.1 | Apache-2.0 OR MIT | Serialisasi msgpack (transitif) |
| `jsonpatch` | 1.49 | BSD-3-Clause | Patch state graf (transitif) |
| `jsonpointer` | 3.12 | BSD-3-Clause | Rujukan JSON (transitif) |
| `xxhash` | 4.1.0 | BSD-2-Clause | Hash cepat untuk idempotensi internal (transitif) |
| `uuid-utils` | 0.20.0 | BSD-3-Clause | UUID cepat (transitif) |
| `httpx2` | 2.18.1 | BSD-3-Clause | Klien HTTP `langsmith` (transitif) |
| `tenacity` | 9.2.1 | Apache-2.0 | Coba ulang (transitif) |
| `websockets` | 17.4 | BSD-3-Clause | Koneksi `langgraph-sdk` (transitif) |
| `zstandard` | 0.26.0 | BSD-3-Clause | Kompresi payload `langsmith` (transitif) |
| `requests` | 2.34.2 | Apache-2.0 | Dependensi `langsmith` (transitif) |
| `requests-toolbelt` | 1.0.0 | Apache-2.0 | Dependensi `langsmith` (transitif) |
| `distro` | 1.9.0 | Apache-2.0 | Deteksi distribusi (transitif) |
| `sniffio` | 1.3.1 | MIT OR Apache-2.0 | Deteksi pustaka async (transitif) |
| `certifi` | 2026.11.20 | MPL-2.0 | Sertifikat CA `requests`/`langsmith` (transitif) |
| `meteorjson` | 3.13.0 | MPL-2.0 AND (Apache-2.0 OR MIT) | Serialisasi `langsmith` (transitif) |
| `asyncpg` | 0.32.0 | Apache-2.0 | Driver PostgreSQL Supabase |
| `pyjwt` | 2.15.1 | MIT | Token Bearer JWT HS256 |
| `python-dotenv` | 1.2.4 | BSD-3-Clause | Membaca `backend/.env` |
| `pydantic` | 2.14.4 | MIT | Validasi payload API |
| `pydantic-core` | 2.50.5 | MIT | Inti validasi pydantic (transitif) |
| `python-multipart` | 0.0.34 | Apache-2.0 | Parser multipart unggah dokumen |
| `mako` | 1.4.3 | MIT | Templat migrasi Alembic (transitif) |
| `markupsafe` | 3.0.4 | BSD-3-Clause | Dependensi Mako (transitif) |
| `click` | 8.5.1 | BSD-3-Clause | Antarmuka perintah Alembic/uvicorn (transitif) |
| `reportlab` | 5.1.3 | BSD | Membuat lampiran audit PDF tanpa memuat isi proposal |
| `tzdata` | 2026.6 | Apache-2.0 | Basis data zona waktu IANA untuk WIB (`Asia/Jakarta`) |

Lisensi `aiosqlite` dibaca dari berkas `LICENSE` paket karena medan metadata
tidak mencantumkannya. Kata sandi memakai `hashlib.scrypt` dari pustaka standar,
jadi tidak ada dependensi hashing tambahan. Tidak ada lisensi AGPL.

`langgraph` (MIT) ditambahkan pada subfase 4.2 sebagai mesin jeda gerbang.
Pohon dependensinya menarik `langchain-core`, `langsmith`, `orjson`, `certifi`,
dan `meteorjson` yang memakai MPL-2.0. MPL-2.0 adalah lisensi copyleft lemah
per berkas: pustaka tetap dipakai sebagai dependensi tanpa mengubah berkas
sumbernya, sehingga tidak menular ke kode Telisik. `LANGSMITH_TRACING` dimatikan
paksa pada `app/main.py` agar state graf tidak pernah dikirim ke layanan jejak.

`python-docx` dipilih sesuai `PONDASI_PROYEK.md` §Batasan Teknis karena margin
dan spasi DOCX berada di pengaturan bagian, bukan paragraf. `pdfplumber` dipilih
untuk PDF karena berbasis `pdfminer.six` dan tidak menarik pustaka AGPL.
`PyMuPDF` tetap dilarang karena AGPL.

`reportlab` 5.1.3 memakai lisensi BSD. Versi dan lisensi dibaca dari metadata
paket terpasang. Font Vera yang disertakan ReportLab dipakai untuk mendukung
huruf Indonesia pada lampiran audit PDF.

`langgraph-checkpoint-postgres` 3.0.5 (MIT) dipakai saat `DATABASE_URL`
PostgreSQL agar jeda Persetujuan Final bertahan lintas proses. Paket ini menarik
`psycopg` 3.3.10 dan `psycopg-pool` 3.3.4 yang berlisensi LGPL-3.0-only.
LGPL-3.0-only adalah copyleft lemah: kedua paket dipakai apa adanya sebagai
dependensi tanpa mengubah berkas sumbernya dan tidak menular ke kode Telisik.
`tzdata` 2026.6 (Apache-2.0) memastikan zona waktu WIB tersedia di semua mesin
pengembangan dan deployment.
