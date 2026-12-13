# AI_USAGE.md — Telisik

Catatan pemakaian asisten AI selama pengembangan, untuk deklarasi pada Surat Pernyataan Orisinalitas dan pitch deck Final (`AGENTS.md` §6, `PLAN.md` subfase 5.3).

## Aturan

- Setiap pemakaian asisten AI dicatat pada tabel di bawah: tanggal, subfase, alat, pekerjaan, dan bentuk peninjauan manusia.
- Asisten AI membantu curah gagasan, dokumentasi, penelusuran galat, dan penulisan kode. Keputusan lingkup, kredensial, persetujuan gerbang, dan penandatanganan dokumen tetap milik manusia.
- Semua kode dan dokumen yang dihasilkan wajib dipahami anggota yang tampil pada Final (`PONDASI_PROYEK.md` §Rencana Pengerjaan).
- Catatan ini tidak memuat isi proposal atau data pribadi.

## Catatan Pemakaian

| Tanggal | Subfase | Alat | Pekerjaan | Peninjauan manusia |
|---|---|---|---|---|
| 12 Des 2026 | 1.2 | opencode (asisten coding) | Menyusun draf `docs/KONTRAK_API.md`: konvensi, skema 17 tabel, kontrak endpoint, 12 alat, state agen, semantik gerbang; memperbarui status di `PLAN.md` | Draf disetujui APIP; menunggu review TEGUH untuk sisi frontend |
| 12 Des 2026 | 1.2 | opencode (asisten coding + reviewer independen) | Audit kontrak dan perbaikan 1.0.1: transisi status, autentikasi SSE, endpoint rantai verifikasi/artifact/share-link, konsistensi payload | Temuan audit diperiksa APIP sebelum diterapkan; perubahan non-breaking diberitahukan ke TEGUH |
| 12 Des 2026 | 1.3 | opencode (asisten coding) | Menelusuri ketentuan penyimpanan data dan pelatihan model pada NVIDIA API Trial ToS, Build NVIDIA, OpenCode Console, DeepSeek, Gemini, OpenAI, dan Anthropic; menyusun §4.1 `PLAN.md`; menambah aturan `LLM_DATA_POLICY` di `docs/KONTRAK_API.md` §11 | APIP memilih NVIDIA NIM tahap gratis untuk data dummy dan menetapkan penyedia berbayar untuk data asli |
| 12 Des 2026 | 1.5 | opencode (asisten coding) | Menulis `scripts/generate_fixtures.py` dan `scripts/seed_fixtures.py`; membuat panduan PDF fiktif, draf DOCX dua bagian, 6 rekaman API sintetis, manifest nilai harapan; menyiapkan `Makefile` target `seed`/`fixtures` | Fixtures diperiksa APIP sebelum dipakai uji |
| 12 Des 2026 | 2.6 | opencode (asisten coding) | Menyiapkan `frontend/` (Next.js, React, TypeScript, Tailwind v3), tipe kontrak, klien API, parser SSE, reducer pelacakan, panel rencana/jejak, dialog pembatalan, mode demo sintetis, 32 uji deterministik, serta `docs/LISENSI_DEPENDENSI.md` | Wajib ditinjau TEGUH sebagai pemilik frontend; integrasi data langsung menunggu endpoint dan medan payload dari APIP |
| 13 Des 2026 | 2.1 | opencode (asisten coding) | Menulis `app/tools/measure_format.py` dan amplop alat; memperluas `scripts/generate_fixtures.py` dengan 10 draf uji format + oracle manifest; menambah uji deterministik tanpa jaringan; memperbarui kontrak 1.0.3, lisensi, Makefile, dan PLAN | Wajib ditinjau APIP sebagai pemilik backend; klarifikasi kontrak aditif diberitahukan ke TEGUH |
| 13 Des 2026 | 2.2 | opencode (asisten coding) | Menambah pembaca PDF berbasis `pdfplumber` pada `measure_format`, 6 draf uji PDF sintetis, uji deterministik tanpa jaringan, perincian kontrak 1.0.4, dan baris lisensi dependensi PDF | Wajib ditinjau APIP; nilai PDF dilaporkan sebagai perkiraan dan tidak dipakai untuk menyimpulkan kepatuhan pasti |
| 13 Des 2026 | 2.3 | opencode (asisten coding) | Menambah tabel `documents`/`rulesets`/`rules` dan migrasi `0002`; menulis `build_checklist` serta ekstraktor tabel panduan; menambah `GET /rulesets`; membuat tabel aturan 18 baris pada fixture panduan; menambah uji cache, versi, isolasi kunci, fallback model, dan API; kontrak 1.0.6 | Wajib ditinjau APIP sebagai pemilik backend; ekstraksi prosa tidak ditebak dan hasil model tidak pernah otomatis aktif |
| 13 Des 2026 | 2.4–2.5 | opencode (asisten coding) | Menulis `crosscheck_citations` dan `check_numbers`, pembaca teks blok DOCX/PDF, 5 draf sitasi (20 entri pustaka), 5 draf angka, 2 uji asap PDF, oracle manifest, uji tanpa jaringan, dependensi `rapidfuzz`, kontrak 1.0.7 | Wajib ditinjau APIP sebagai pemilik backend; nilai PDF tetap perkiraan pada pengukuran format dan batas angka hanya dari aturan ruleset |
| 13 Des 2026 | 2.6 | opencode (asisten coding) | Menyiapkan sisi backend panel pelacakan: aplikasi FastAPI, tabel `users`/`projects`/`runs`/`run_events` lewat Alembic, login JWT HS256 dengan hash scrypt, endpoint `GET /runs/{id}`, daftar + SSE `GET /runs/{id}/events`, `POST /runs/{id}/cancel`, `GET /projects/{id}`, `GET /meta/tools`, seed run sintetis, pemutar event demo, dan 71 uji backend; kontrak naik ke 1.0.5 | Wajib ditinjau APIP sebagai pemilik backend dan TEGUH untuk integrasi panel; angka ETA dan progres hanya berasal dari payload event |
