# Revisi_PLAN.md — Rencana Pelaksanaan Perluasan 3 Jenis Proposal

**Versi**: 0.1  
**Tanggal**: 17 Desember 2026  
**Berbasis**: `PONDASI_PROYEK.md` rev 0.4, `REVISI/ALASAN_TIDAK_SEMUA_JENIS_PROPOSAL.md`

---

## 1. Ringkasan Perubahan

- Hapus kata "hibah" di seluruh kode, UI, dan dokumen
- Tambah 2 ruleset baru: **PKM** (Pengabdian Masyarakat), **Pendidikan**
- Alat 100% reusable untuk PKM, 70% untuk Pendidikan (sitasi opsional)
- Enum `ProposalType`: `penelitian` | `pengabdian` | `pendidikan`

---

## 2. Subfase Tambahan (Minggu 2-3)

| Subfase | Tanggal | Tanggung Jawab | Keluaran | Status |
|---|---|---|---|---|
| **2.1** Ruleset PKM | 14-16 Des | APIP | Migrasi DB `proposal_type` selesai; tabel aturan PKM contoh belum | ◐ |
| **2.2** Ruleset Pendidikan | 17-19 Des | APIP | Tabel aturan Pendidikan, aturan non-sitasi (format, angka, struktur) | ☐ |
| **2.3** UI Pemilih Jenis | 14-16 Des | TEGUH | Dropdown "Jenis Proposal" di Buat Proyek, validasi bersyarat | ☑ |
| **2.4** Integrasi Ruleset Engine | 17-19 Des | APIP | `build_checklist` terima `proposal_type`, pilih ruleset sesuai | ◐ |
| **2.5** Uji 3 Jenis | 20-22 Des | ALL | Uji enum & isolasi ruleset lulus; 3 draf uji per jenis belum | ◐ |
| **2.6** Update Kontrak API | 14-15 Des | APIP | `docs/KONTRAK_API.md` v1.0.20 tambah `proposal_type` di proyek, ruleset, alat, state | ☑ |
| **2.10** Autentikasi & Akun | 18-20 Des | APIP + TEGUH | Register, reset sandi, tiga layar auth, penjaga sesi, dialog keluar, uji | ◐ |

---

## 3. Perubahan Kode (File Terpengaruh)

### Backend

| File | Jenis Perubahan | Detail |
|---|---|---|
| `backend/app/db/models.py` | **Tambah** enum `ProposalType`, kolom `project.proposal_type`, index | Migrasi Alembic baru |
| `backend/app/services/rulesets.py` | **Edit** `find_cached_ruleset`, `load_rules` terima `proposal_type` | Filter ruleset per jenis |
| `backend/app/tools/build_checklist.py` | **Edit** payload terima `proposal_type`, validasi wajib | Pilih ruleset sesuai jenis |
| `backend/app/agent/nodes/*.py` | **Edit** pass `proposal_type` ke alat | Triage, compliance, citations, numbers |
| `backend/app/api/routes/projects.py` | **Edit** CREATE project terima `proposal_type` | Validasi enum, default `penelitian` |
| `backend/app/services/numbers.py` | **Edit** `limits_from_rules` aware `proposal_type` | Angka plafon per jenis |
| `backend/app/services/citations.py` | **Edit** `crosscheck_blocks` skip untuk Pendidikan | Flag `citation_required` per jenis |
| `backend/app/api/routes/auth.py` | **Tambah** `register`, `password-reset/request`, `password-reset/confirm` | Lengkapi kontrak §5.2; rate limit login; reset token hash |
| `backend/app/services/security.py` | **Edit** helper token reset + koreksi kontrak | `hashlib.scrypt` bukan Argon2id/bcrypt |
| `backend/migrations/versions/0010_password_reset.py` | **Baru** tabel `password_reset_tokens` | Hash token, kedaluwarsa, sekali pakai |

### Frontend

| File | Jenis Perubahan | Detail |
|---|---|---|
| `frontend/src/components/new-project/CreateProjectView.tsx` | **Edit** tambah dropdown Jenis Proposal | Pilih: Penelitian / Pengabdian / Pendidikan |
| `frontend/src/components/new-project/ProjectInfoSection.tsx` | **Edit** field `proposal_type` wajib | Validasi client-side |
| `frontend/src/lib/api.ts` | **Edit** type `CreateProjectRequest` tambah `proposal_type` | Sync dengan kontrak API |
| `frontend/src/app/projects/new/page.tsx` | **Edit** handle submit dengan `proposal_type` | Pass ke backend |
| `frontend/src/components/workspace/FindingList.tsx` | **Edit** sembunyikan sitasi untuk Pendidikan | Conditional rendering |
| `frontend/src/components/approvals/*` | **Edit** label/opsional per jenis | UX konsisten |
| `frontend/src/app/login/page.tsx` | **Baru** form login | `POST /auth/login`, navigasi daftar/lupa sandi |
| `frontend/src/app/daftar/page.tsx` | **Baru** form registrasi | `POST /auth/register`, peran `pengusul` tetap |
| `frontend/src/app/lupa-sandi/page.tsx` | **Baru** form permintaan reset | `POST /auth/password-reset/request`, selalu "tautan terkirim" |
| `frontend/src/app/reset-sandi/page.tsx` | **Baru** form sandi baru | `POST /auth/password-reset/confirm?token=`, sukses → `/login` |
| `frontend/src/components/auth/*` | **Baru** kartu split, input, modal keluar | Pakai `fieldStyles.ts`, render 01/02/03/05/26 |
| `frontend/src/lib/api/auth.ts` | **Edit** klien register, reset, token helpers | Simpan `telisik.access_token` |
| `frontend/src/components/layout/UserChip.tsx` | **Edit** logout hapus token, arahkan ke `/login` | Mode demo tetap tanpa login |

### Dokumen & Kontrak

| File | Jenis Perubahan |
|---|---|
| `docs/KONTRAK_API.md` | **Edit** §5 Project, §6 Tools, §9 State: tambah `proposal_type` |
| `docs/KONTRAK_API.md` | **Edit** §1.3 hash scrypt, §5.2 lengkap endpoint auth | Koreksi hash, register, reset sandi |
| `PONDASI_PROYEK.md` | **Done** (rev 0.4) |
| `REVISI/ALASAN_TIDAK_SEMUA_JENIS_PROPOSAL.md` | **Done** (referensi) |

---

## 4. Tolok Ukur Tambahan

| Ukuran | Target | Cara Verifikasi |
|---|---|---|
| Akurasi ruleset PKM | 10/10 aturan lolos uji | `pytest tests/test_ruleset_pkm.py` |
| Akurasi ruleset Pendidikan | 8/10 aturan (non-sitasi) lolos uji | `pytest tests/test_ruleset_pendidikan.py` |
| Waktu pilih jenis → ruleset load | < 500ms | Log `build_checklist` duration |
| UI dropdown responsif | < 100ms render | Lighthouse / manual |
| `make check` hijau 3 jenis | 0 error, 0 warning | CI pipeline |
| Test coverage 3 jenis | ≥ 80% per modul baru | `pytest --cov` |
| Rate limit login | 429 setelah 10/menit IP+surel | `pytest tests/test_auth.py` |
| Reset sandi selalu 202 request | 0 enumerasi akun | `pytest tests/test_auth.py` |

---

## 5. Risiko & Mitigasi

| Risiko | Probabilitas | Dampak | Mitigasi |
|---|---|---|---|
| Aturan Pendidikan kompleks (RPS, CPMK, asesmen) | Sedang | Tinggi | Batasi v1 ke: format, angka, struktur wajib; sitasi opsional. Ruleset detail di Roadmap Fase 1. |
| UI bingung 3 jenis | Rendah | Sedang | Copy microcopy dari panduan LPPM resmi. Tooltip per jenis. |
| Deadline 6 Jan terancam | Rendah | Kritis | Timebox ruleset 2 hari masing-masing, paralel UI. Daily standup 15 menit. |
| Migrasi DB `proposal_type` gagal | Rendah | Tinggi | Test migrasi di staging dulu. Rollback plan: `alembic downgrade -1`. |
| Crossref/OpenAlex rate limit saat uji 3 jenis | Sedang | Sedang | Pakai fixture `tests/fixtures/crossref_*.json`, mock di test. |
| Rate limit login tidak efektif | Rendah | Tinggi | `LoginLimiter` pakai Redis/memory; uji beban lokal 10 req/menit. |
| Reset token token tercipta lemah / replay | Rendah | Tinggi | Token 32 byte random; hash SHA-256 disimpan; kedaluwarsa 15 menit; sekali pakai. |
| Mode demo bocor ke rute live | Rendah | Sedang | Penjaga rute cek `NEXT_PUBLIC_TRACKING_DEMO`; auth dilewati hanya pada `demo=true`. |

---

## 6. Keputusan Tertunda (Perlu Diskusisi Lanjut)

- [ ] Nama enum di DB: `PROPOSAL_TYPE` vs `SCHEME_CATEGORY` (saat ini: `ProposalType`)
- [ ] Apakah Pendidikan butuh verifikasi referensi minimal (DOAJ saja) untuk proposal yang *pakai* sitasi?
- [ ] Fallback ruleset generic jika skema tidak dikenal (misal `default` per jenis)
- [ ] Penamaan skema di UI: `scheme_code` vs `scheme_name` vs `skema_hibah` (sekarang: `scheme_code` + `scheme_name`)
- [ ] Halaman reset sandi terpisah: `/reset-sandi?token=` (sudah disepakati)

---

## 7. Checklist Selesai per Subfase

### Subfase 2.1-2.2 (Ruleset)
- [ ] Migrasi `proposal_type` diterapkan (`alembic upgrade head`)
- [ ] Ruleset PKM minimal 15 aturan (format, struktur, sitasi, angka, administrasi)
- [ ] Ruleset Pendidikan minimal 10 aturan (format, struktur, angka, CPMK, asesmen, modul)
- [x] `build_checklist` load ruleset benar per `proposal_type`

### Subfase 2.3 (UI)
- [x] Dropdown muncul di Buat Proyek
- [x] Validasi: `proposal_type` wajib, enum valid
- [x] Default `penelitian` (backward compat)

### Subfase 2.4 (Engine)
- [x] `build_checklist` filter ruleset by `proposal_type`
- [ ] `crosscheck_citations` skip untuk Pendidikan (belum ada titik pemanggilan alat)
- [ ] `check_numbers` pakai limits per jenis (belum ada titik pemanggilan alat)
- [ ] Triage & scoring aware `proposal_type`

### Subfase 2.5 (Uji)
- [ ] 3 draf uji per jenis di `tests/fixtures/`
- [x] `make test` lolos (backend + frontend)
- [x] `make check` hijau

### Subfase 2.10 (Autentikasi & Akun)
- [x] `POST /auth/register` membuat akun `peneliti`, `409 EMAIL_TAKEN`, sandi ≥ 8
- [x] `POST /auth/password-reset/request` selalu `202`, tidak enumerasi akun
- [x] `POST /auth/password-reset/confirm` `204`, token 15 menit, sekali pakai
- [x] Tiga layar auth desktop + varian 390px sesuai render 01/02/03/05/26
- [x] Rute proyek dan beranda menolak tanpa token → `/login?next=…`
- [x] Logout hapus `telisik.access_token` → `/login`
- [x] Mode demo hanya mengganti data pelacakan; login tetap wajib (middleware server menolak beranda/rute proyek tanpa cookie sesi)
- [x] Tombol "Set Akun" di form masuk menampilkan akun demo dan akun terdaftar dari peramban untuk diisi otomatis
- [x] Form daftar tanpa pilihan peran, label "Email", dan "Nama Lengkap" tanpa gelar
- [x] Sesi geser 60 menit: token baru lewat `X-Refreshed-Token` tiap request, expiry diperbarui frontend, sesi kedaluwarsa diarahkan masuk ulang
- [x] `make test` lolos; uji register, login, rate limit, reset, penjaga rute, penyegaran sesi

---

## 8. Sinkronisasi GitHub (Wajib Setiap Sesi)

| Cabang | Commit Terakhir | Didorong | PR | Aksi Manual |
|---|---|---|---|---|
| `feat/proposal-type-3jenis` | `cfd15ae` | ya | #45 | tidak ada |
| `feat/auth-login-register` | `fd5576b` | ya | #47 | Sudah digabung ke `main` (backend 2.10) |
| `feat/tampilan-auth-frontend` | `34411d8` | ya | #48 | Sudah digabung ke `main` (frontend 2.10) |
| `feat/sesi-geser-60-menit` | `4030a84` | ya | #49 | Sudah digabung ke `main` (sesi geser 60 menit) |
| `fix/panel-login-simetris` | `2f37276` | ya | #51 | Menunggu peninjauan TEGUH dan merge; padding kiri panel login |
| `refactor/peran-peneliti-backend` | `7ec039c` | ya | #52 | Menunggu tinjauan APIP/TEGUH dan merge; Tahap 1 backend peran peneliti dan Persetujuan Final tunggal |
| `feat/tautan-baca-saja-backend` | `0fcb268` | ya | #53 | Menunggu tinjauan APIP/TEGUH dan merge; Tahap 2 backend tautan baca-saja tanpa login (stacked di atas #52) |
| `feat/peran-peneliti-frontend` | `ef9d742` | ya | #61 | Menunggu tinjauan APIP/TEGUH dan merge; 4 skema proposal dengan 10 aturan nyata, validasi jenis proposal vs ruleset, opsi "Pilih skema" dihapus, hapus teks tenggat skema, validasi sign-up (nama pengguna unik, email umum "Email tidak valid", sandi kombinasi + progress bar, konfirmasi hapus + truly delete akun dari set akun, pisahkan pesan nama vs email), halaman project (Ruang Kerja / Persetujuan / Riwayat / Pemeriksaan) tidak lagi paksa konten demo saat sesi login valid, beranda/sidebar gunakan data asli saat sesi valid (akun baru kosong; PR #56 sudah digabung ke `feat/tautan-baca-saja-backend`) |
| `feat/sprint-a-alur-live` | `3a8a2fb` | ya | #82 | Sprint A alur live: endpoint temuan, 6 alat kanonik, worker pra-Persetujuan Final, checkpointer PostgreSQL, seed draf nyata; menunggu tinjauan APIP/TEGUH dan merge |

> **Catatan**: Setiap sesi coding wajib berakhir dengan push ke GitHub. Commit lokal saja = pekerjaan belum selesai.

---

## 9. Referensi Cepat

| Dokumen | Lokasi |
|---|---|
| Blueprint utama | `PONDASI_PROYEK.md` (rev 0.4) |
| Alasan 3 vs 10 jenis | `REVISI/ALASAN_TIDAK_SEMUA_JENIS_PROPOSAL.md` |
| File hukum referensi | `REVISI/BAHAN ATURAN TENTANG PROPOSAL.md` |
| Daftar 10 jenis | `REVISI/INOVASI, JENIS PROPOSAL.md` |
| Kontrak API (akan diupdate) | `docs/KONTRAK_API.md` |
| AI Usage Declaration | `docs/AI_USAGE.md` |

---

## 10. Peran Peneliti dan Persetujuan Final Tunggal (Tahap 1 Backend dan Tahap 3 Frontend)

**Status**: ✅ Selesai untuk backend (Tahap 1, 19 Des 2026) dan frontend (Tahap 3, 19 Des 2026); UI tamu tautan baca-saja selesai pada Tahap 4 (19 Des 2026).

### Ringkasan Keputusan

- Peran akun tunggal: `peneliti`. Peran `peninjau` dan akun demo peninjau dihapus.
- `projects.reviewer_id`, validasi/penugasan peninjau, serta akses proyek lintas peran dihapus. Semua akses proyek hanya pemilik (`owner_id`).
- Status proyek: `draft`, `checking`, `needs_revision`, `submitted`, `archived` (hapus `awaiting_review`).
- Status run: `queued`, `running`, `awaiting_approval`, `completed`, `rejected`, `failed`, `cancelled` (hapus `awaiting_gate1`/`awaiting_gate2`).
- Gerbang 1 dan Gerbang 2 diganti satu **Persetujuan Final** per temuan (`accept`/`edit`/`reject`); keputusan `authorize` dihapus.
- Endpoint baru: `GET /runs/{run_id}/approvals` dan `POST /runs/{run_id}/final-approval`; gerbang tetap menunggu sebelum agen menulis revisi atau mengirim paket. Run tanpa temuan dilewati hanya setelah audit `final_approval_skipped_no_findings`.
- Tautan baca-saja tanpa login bersifat hanya-baca dengan masa berlaku 1–30 hari (default 7) yang dipilih peneliti; implementasi backend dijadwalkan Tahap 2 dan frontend Tahap 4.
- Kontrak API naik ke 1.0.23.

### Subfase dan Status

| Tahap | Lingkup | Status |
|---|---|---|
| Tahap 1 | Backend peran `peneliti` dan Persetujuan Final tunggal; migrasi `0011_peran_peneliti`; uji deterministik; kontrak 1.0.23 | ✅ |
| Tahap 2 | Backend tautan baca-saja tanpa login (masa berlaku 1–30 hari, default 7); migrasi `0012_tautan_baca_saja`; uji deterministik; kontrak 1.0.24 | ✅ |
| Tahap 3 | Frontend peran peneliti dan layar Persetujuan Final; tipe/kontrak 1.0.24; uji deterministik | ✅ |
| Tahap 4 | Frontend tautan baca-saja dan penyesuaian tipe/kontrak; halaman publik `/share/{token}` + UI kelola tautan; uji deterministik | ✅ |

---

## 11. Tautan Baca-Saja Tanpa Login (Tahap 2 Backend)

**Status**: ✅ Selesai untuk backend (Tahap 2, 19 Des 2026) dan frontend (Tahap 4, 19 Des 2026).

### Ringkasan Keputusan

- Tabel `share_links` (migrasi `0012_tautan_baca_saja`): `id`, `project_id` cascade, `token_hash` SHA-256 unik, `expires_at`, `revoked_at`, `created_by`, `created_at`. Token asli 32 byte URL-safe hanya dikembalikan sekali saat pembuatan.
- Endpoint: `POST /projects/{id}/share-links` (pemilik, wajib `Idempotency-Key`, default 7 hari, rentang 1–30 hari, dibatasi `retention_expires_at`), `GET /projects/{id}/share-links` (tanpa token asli), `DELETE /share-links/{id}` (pemilik), dan `GET /share/{token}` (publik, tanpa login).
- Respons publik hanya memuat judul, skema, label tenggat, hitungan kesiapan, temuan tanpa kutipan, status referensi tanpa metadata mentah, dan penafian; header `X-Robots-Tag: noindex`.
- Galat: `404 NOT_FOUND` untuk token tidak ada/kedaluwarsa, `410 GONE` untuk tautan dicabut, `429 RATE_LIMITED` dengan `Retry-After` per token (`SHARE_RATE_LIMIT_PER_MINUTE`, default 60).
- Audit `share.created` dan `share.revoked` tanpa token asli; tautan ikut terhapus saat proyek dihapus atau retensi berakhir.
- URL publik memakai `PUBLIC_APP_URL` (fallback `FRONTEND_URL`, default `http://localhost:3000`). Kontrak API naik ke 1.0.24.

---

## 12. Sprint A Alur Live End-to-End

**Status**: Selesai untuk backend (22 Des 2026); menunggu tinjauan APIP dan uji asap lintas perangkat.

### Ringkasan Keputusan

- Alur live: run `queued` diklaim worker menjadi `running`, pipeline pra-Persetujuan Final berjalan penuh, lalu run berhenti di `awaiting_approval` dengan event `gate {gate:1}` dan jeda graf `final_approval`. Worker tidak membuat baris `approvals`, revisi, atau artifact.
- Endpoint temuan `GET /runs/{run_id}/findings` dan `GET /findings/{finding_id}` tersedia (kontrak 1.0.x temuan).
- Enam alat kanonik baru: `read_document`, `check_compliance`, `query_crossref`, `query_openalex`, `query_doaj`, `find_replacement`, dengan layanan `document_structure`, `compliance`, dan uji deterministik tanpa jaringan.
- Worker `backend/app/services/job_worker.py` menjalankan 8 langkah rencana (`ensure_ruleset`, `read_and_measure`, `run_deterministic_checks`, `verify_references`, `triage_and_score`, `find_replacement`, `build_proposals`, `final_approval`), verifikasi referensi per entri, temuan + skor kesiapan, serta kegagalan berkode kontrak (`POLICY_VIOLATION`, `DOCUMENT_NOT_FOUND`, `RULESET_NOT_FOUND`, `UPSTREAM_*`, `INTERNAL`) dengan event dan audit `run.failed`.
- Checkpointer: `AsyncPostgresSaver` dibuka di lifespan saat `DATABASE_URL` PostgreSQL (`setup()` otomatis, URL `postgresql+asyncpg://` dikonversi ke `postgresql://`); SQLite/uji memakai `InMemorySaver`. Dependensi baru: `langgraph-checkpoint-postgres` 3.0.5 (MIT), `psycopg` 3.3.10 dan `psycopg-pool` 3.3.4 (LGPL-3.0-only), `tzdata` 2026.6 (Apache-2.0), semuanya tercatat di `docs/LISENSI_DEPENDENSI.md`.
- Setting baru: `OPENALEX_MAILTO`, `OPENALEX_API_KEY`, `WORKER_ENABLED` (default `true`), `WORKER_POLL_SECONDS` (default `2`), terdokumentasi di `backend/.env.example` dan kontrak 1.0.25.
- Seed demo: 18 aturan panduan per skema (selaras `fixtures/manifest.json`, halaman panduan 3), institusi `Universitas Contoh`, tahun ruleset dihitung dari tenggat WIB sehingga cocok dengan tahun proyek, draf DOCX sintetis `fixtures/drafts/proposal_fiktif_v1.docx` disalin ke penyimpanan dan tertaut sebagai `base_document_id`, serta `run.ruleset_id` terisi.
- Verifikasi: uji integrasi worker `backend/tests/test_job_worker.py` (alur `queued -> awaiting_approval`, idempotensi, pemilihan run terlama, kegagalan kontrak, lifespan), uji format/angka/sitasi, uji seed pada SQLite nyata, dan pemeriksaan `make check`.
