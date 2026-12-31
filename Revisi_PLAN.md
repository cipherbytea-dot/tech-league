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
| **2.1** Ruleset PKM | 14-16 Des | APIP | Migrasi DB `proposal_type` selesai; ruleset demo `PPS-2026` 21 aturan (format, struktur, sitasi, angka, administratif) | ☑ |
| **2.2** Ruleset Pendidikan | 17-19 Des | APIP | Ruleset demo `PD-2026` 18 aturan non-sitasi (format, struktur, CPMK, asesmen, modul, angka) | ☑ |
| **2.3** UI Pemilih Jenis | 14-16 Des | TEGUH | Dropdown "Jenis Proposal" di Buat Proyek, validasi bersyarat | ☑ |
| **2.4** Integrasi Ruleset Engine | 17-19 Des | APIP | `build_checklist` terima `proposal_type`, pilih ruleset sesuai | ◐ |
| **2.5** Uji 3 Jenis | 20-22 Des | ALL | Uji enum & isolasi ruleset lulus; 9 draf uji (3 per jenis) dan uji ruleset PKM/Pendidikan | ☑ |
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
- [x] Migrasi `proposal_type` diterapkan (`alembic upgrade head`)
- [x] Ruleset PKM minimal 15 aturan (format, struktur, sitasi, angka, administrasi)
- [x] Ruleset Pendidikan minimal 10 aturan (format, struktur, angka, CPMK, asesmen, modul)
- [x] `build_checklist` load ruleset benar per `proposal_type`

### Subfase 2.3 (UI)
- [x] Dropdown muncul di Buat Proyek
- [x] Validasi: `proposal_type` wajib, enum valid
- [x] Default `penelitian` (backward compat)

### Subfase 2.4 (Engine)
- [x] `build_checklist` filter ruleset by `proposal_type`
- [x] `crosscheck_citations` skip untuk Pendidikan (flag `citation_required`, node deterministik, dan verifikasi referensi menandai langkah `skipped`)
- [x] `check_numbers` pakai limits per jenis (`limits_from_rules(rules, proposal_type)`, penimpaan `params.by_proposal_type`)
- [x] Triage & scoring aware `proposal_type` (temuan sitasi Pendidikan dikecualikan dari skor)

### Subfase 2.5 (Uji)
- [x] 3 draf uji per jenis di `fixtures/drafts/{penelitian,pengabdian,pendidikan}/` (9 draf, tercatat di `fixtures/manifest.json`)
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
| `feat/peran-peneliti-frontend` | `ef9d742` | ya | #61 | Sudah digabung ke `main` (halaman project tidak lagi paksa konten demo saat sesi login valid; PR #60 dan #61) |
| `fix/ruang-kerja-akun-baru-kosong` | `9c2b959` | ya | #62 | Menunggu tinjauan TEGUH/APIP; Ruang Kerja, Persetujuan, dan Riwayat kosong untuk akun baru (§12): item sidebar tetap tampil dan menaut ke proyek sendiri atau empty state layar masing-masing (`/ruang-kerja`, `/persetujuan`, `/riwayat`), proyek terakhir diambil dari API, badge demo dihapus untuk sesi valid, Buat Proyek memakai backend nyata untuk sesi valid |
| `feat/integrasi-model-ai` | `667a71e` | ya | #64 | Sudah digabung ke `main` (integrasi `ReasoningProvider`, ekstraksi aturan model, node `plan_work` dan `build_proposals`; §13) |
| `fix/uji-monitoring-run-now` | `5ca575f` | ya | #65 | Sudah digabung ke `main` (uji `run-now` pemantauan memakai retensi relatif terhadap jam nyata agar tidak kedaluwarsa) |
| `chore/penyedia-qwen4` | `89bdfab` | ya | #66 | Sudah digabung ke `main` (`.env.example` memakai `qwen/qwen4-35b-a3b`, policy contoh `synthetic_only`, kunci contoh dikosongkan) |
| `fix/akun-baru-ruleset-localstorage` | `34b5280` | ya | #67 | Menunggu tinjauan TEGUH/APIP dan merge; akun terdaftar tidak menyimpan kata sandi di localStorage, data lama dibersihkan, pesan ruleset kosong mengarah ke `make seed-demo` (§12) |
| `fix/pilih-jenis-lalu-skema` | `ae4f485` | ya | #69 | Menunggu tinjauan TEGUH/APIP dan merge; jenis proposal dipilih dulu lalu skema disaring per jenis; menggantikan pendekatan #68 (§12) |
| `feat/tambah-event-thought` | `918edff` | ya | #72 | Sudah digabung ke `main` (Tugas 4 Fase 3: event `thought` aditif; kontrak 1.0.25) |
| `feat/rencana-kerja-berbasis-goal` | `797d5c9` | ya | #73 | Digabung ke `main` melalui PR #76 (stacked; Tugas 1 Fase 3: rencana kerja berbasis `goal` dengan validasi model, fallback beralasan, dan `PlanStep.reason`; kontrak 1.0.26) |
| `feat/find-replacement` | `5a19a0c` | ya | #74 | Digabung ke `main` melalui PR #76 (stacked; Tugas 2 Fase 3: alat dan node `find_replacement`, usulan aditif `references.replacement` + `replacement_proposals`, kode galat `REFERENCE_NOT_FOUND`; kontrak 1.0.27) |
| `feat/rule-extraction-model` | `8be2e24` | ya | #75 | Digabung ke `main` melalui PR #76 (stacked; Tugas 3 Fase 3: provider ekstraksi aturan diteruskan ke `build_checklist`, aturan model dipaksa `model`/`catatan`, event `thought` + `tool_result` `build_checklist` `extraction`/`reason`; kontrak 1.0.28) |
| `feat/rapikan-state-kontrak` | `012f5a4` | ya | #76 | Digabung ke `main`; Fase 3 lengkap: Tugas 4, 1, 2, 3, 5 (kontrak 1.0.25–1.0.29; `InMemorySaver` + tabel domain sebagai sumber kebenaran) |
| `feat/sprint-d-tiga-jenis` | `d6cdb43` | ya | #85 | Menunggu peninjauan APIP/TEGUH dan merge; Sprint D: ruleset PPS-2026 (21 aturan) & PD-2026 (18 aturan non-sitasi), skip sitasi/referensi Pendidikan, batas angka per jenis, triage sadar jenis, 9 draf uji, kontrak 1.0.34 |
| `fix/llm-healthcheck-degradasi` | `bc64589` | ya | #77 | Menunggu tinjauan APIP/TEGUH dan merge; Bagian A: health-check `GET /meta/llm`, timeout koneksi 5 detik, retry model ≤ 2, event degradasi `llm_degraded`, badge "Mode tanpa model AI", kontrak 1.0.30 |
| `feat/sprint-a-alur-live` | `3a8a2fb` | ya | #82 | Sprint A alur live: endpoint temuan, 6 alat kanonik, worker pra-Persetujuan Final, checkpointer PostgreSQL, seed draf nyata; menunggu tinjauan APIP/TEGUH dan merge |
| `feat/hapus-tenggat-skema-gaya` | `c344c2d` | ya | #83 | PR A (§21): hapus tenggat serta pilihan skema/gaya pustaka; kontrak 1.0.32; menunggu tinjauan APIP/TEGUH dan merge |
| `feat/modal-hapus-stabilitas-llm` | `d19deef` | ya | #84 | PR B (§22): modal hapus proyek di Riwayat/Beranda dan stabilisasi panggilan model AI; kontrak 1.0.33; menunggu tinjauan APIP/TEGUH dan merge |
| `fix/pipeline-selesai-otomatis` | `d0a61c5` | ya | #86 | Perbaikan A/B/C (§23) dan E/F/H (§24): pipeline mencapai status terminal, Persetujuan Final otomatis dengan audit `auto`, rencana ditutup setelah selesai, `LLM_TIMEOUT_SECONDS` dihapus, progres non-`skipped`, kontrak 1.0.35; menunggu tinjauan APIP/TEGUH |
| `fix/lengkapi-frontend-audit` | `7a3e529` | ya | #87 | Diintegrasikan ke `main` melalui PR #90 (sebelumnya hanya di-merge ke `feat/sprint-d-tiga-jenis`); audit web frontend (§26): bukti/keyakinan temuan, nama skema demo, hapus akun aman, header keamanan/CSP, aksesibilitas 390px; celah backend `POST /runs/{id}/send` dan cookie HttpOnly dicatat |
| `fix/selamatkan-audit-frontend` | `91dad22` | ya | #90 | P0: integrasi PR #87 ke `main`; konflik awal `Revisi_PLAN.md`/`docs/AI_USAGE.md` diselesaikan dengan mempertahankan catatan PR #86 dan #87; konflik lanjutan dengan `main` (PR #89) pada `approvals/live.ts`, `model.ts`, `model.test.ts`, `useApprovalGate.ts`, dan dua dokumen diselesaikan dengan mempertahankan bukti/keyakinan temuan serta state Persetujuan jujur; `make check` hijau (backend 571 lulus/2 dilewati, frontend 309 lulus); sudah di-merge ke `main` lewat PR #90 (`bf521ec`) |
| `fix/integritas-persetujuan-proyek` | `1d25cd6` | ya | #89 | Integritas Persetujuan Final otomatis dan UI jujur (§25): rencana/status selesai idempoten, event `plan` Persetujuan Final, replay `replayed: true`, field proyek `updated_at`/`awaiting_approval`, state selesai baca-saja, bulk khusus run warisan, pemilih proyek dan badge nyata, kontrak 1.0.36; sudah di-merge ke `main` lewat PR #89 (`210d4a8`) |
| `feat/pagination-daftar` | `afd682a` | ya | #91 | P3 (§27): pagination sisi klien 10 entri per halaman pada Persetujuan, Ruang Kerja, Beranda, dan tiga daftar Riwayat; base dipindah ke `main` setelah PR #90 masuk dan konflik dokumen dengan PR #89/#90 diselesaikan; `make check` hijau (backend 571 lulus/2 dilewati, frontend 317 lulus); menunggu tinjauan TEGUH/APIP dan merge |
| `feat/jalankan-windows` | `a2fa39c` | ya | #97 | Peluncur otomatis Windows (§28): bootstrap uv/Node/Python portabel, `.env` otomatis, SQLite + seed demo, perbaikan path SQLite dan seed; backend 577 lulus/2 dilewati, frontend 317 lulus; menunggu tinjauan APIP/TEGUH dan merge |
| `feat/landing-beranda` | `c58cf74` | ya | #98 | Landing publik redesain 3 viewport di `/` dan dasbor pindah ke `/beranda` (§29): token dan font baru, header sticky dengan drawer seluler, workbench simulasi pustaka bertab, pipeline lima baris, section cobalt, batas klaim, footer tiga kolom, tiga status referensi, dialog privasi; `/` selalu menampilkan landing termasuk untuk pengguna bersesi dengan tombol `Buka dasbor`; frontend 334 lulus, lint/tsc/build hijau; sudah di-merge ke `main` lewat PR #98 (`344ed2b`) |
| `feat/ganti-logo-telisik-baru` | `8d670cb` | ya | #99 | Logo Telisik terbaru (§30): komponen bersama `TelisikLogo` dari `logo-telisik.svg`, `Brand` dan `LandingLogo` memakai logo baru di login, daftar, pemulihan sandi, beranda/sidebar, dan landing; frontend 336 lulus, lint/tsc/build hijau; di-merge ke `main` lewat PR #99 atas instruksi pengguna |
| `feat/rencana-lengkap-ui-persetujuan` | `d71adcb` | ya | #100 (merged) / #101 | Ruang Kerja percakapan, hapus tautan baca-saja, rename Peninjauan Hasil (§31–§32): endpoint/tabel chat, migrasi 0016, rerun draf terbaru, kartu Ruang Kerja bertinggi terbatas dengan tab Percakapan/Hasil, kontrak 1.0.38; `make check` hijau (backend 575 lulus/2 dilewati, frontend 351 lulus); PR #100 sudah di-merge ke `main`, tindak lanjut kartu bertab terbuka di PR #101 menunggu tinjauan APIP/TEGUH |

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

**Status**: ✅ Selesai untuk backend (Tahap 1, 19 Des 2026) dan frontend (Tahap 3, 19 Des 2026); UI tamu tautan baca-saja selesai pada Tahap 4 (19 Des 2026). Catatan 31 Des 2026: seluruh tautan baca-saja dihapus total; lihat §31.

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

> Catatan 31 Des 2026: fitur tautan baca-saja dihapus total lewat migrasi `0016_chat_dan_hapus_tautan` dan digantikan percakapan Ruang Kerja; lihat §31. Bagian ini dipertahankan sebagai catatan historis.

**Status**: ✅ Selesai untuk backend (Tahap 2, 19 Des 2026) dan frontend (Tahap 4, 19 Des 2026).

### Ringkasan Keputusan

- Tabel `share_links` (migrasi `0012_tautan_baca_saja`): `id`, `project_id` cascade, `token_hash` SHA-256 unik, `expires_at`, `revoked_at`, `created_by`, `created_at`. Token asli 32 byte URL-safe hanya dikembalikan sekali saat pembuatan.
- Endpoint: `POST /projects/{id}/share-links` (pemilik, wajib `Idempotency-Key`, default 7 hari, rentang 1–30 hari, dibatasi `retention_expires_at`), `GET /projects/{id}/share-links` (tanpa token asli), `DELETE /share-links/{id}` (pemilik), dan `GET /share/{token}` (publik, tanpa login).
- Respons publik hanya memuat judul, skema, label tenggat, hitungan kesiapan, temuan tanpa kutipan, status referensi tanpa metadata mentah, dan penafian; header `X-Robots-Tag: noindex`.
- Galat: `404 NOT_FOUND` untuk token tidak ada/kedaluwarsa, `410 GONE` untuk tautan dicabut, `429 RATE_LIMITED` dengan `Retry-After` per token (`SHARE_RATE_LIMIT_PER_MINUTE`, default 60).
- Audit `share.created` dan `share.revoked` tanpa token asli; tautan ikut terhapus saat proyek dihapus atau retensi berakhir.
- URL publik memakai `PUBLIC_APP_URL` (fallback `FRONTEND_URL`, default `http://localhost:3000`). Kontrak API naik ke 1.0.24.

---

## 12. Ruang Kerja Kosong untuk Akun Baru

**Status**: ✅ Selesai (21 Des 2026).

### Ringkasan Keputusan

- Sesi valid selalu memakai data API; data demo sintetis hanya untuk pengunjung tanpa sesi (`resolveDemoMode(envDemo, hasSession)` di `lib/auth/guards.ts`), konsisten dengan perbaikan Beranda (commit `989bc8f`) dan gating server-side `hasValidServerSession` dari #61.
- `WorkspaceView` dan `useCreateProjectForm` memakai mode efektif tersebut: pengguna masuk tidak lagi melihat temuan/pustaka sintetis di Ruang Kerja, dan proyek yang dibuat benar-benar tersimpan di backend (sebelumnya diarahkan ke `demo-pdp-2026`).
- `MainNav` tidak lagi jatuh ke `DEMO_PROJECT_ID` untuk pengguna masuk. Item Ruang Kerja/Persetujuan/Riwayat **tetap tampil** (menggantikan perilaku #61 yang menyembunyikannya saat belum ada proyek): tautan memakai proyek pada route, lalu proyek terakhir milik pengguna (`listProjects({ limit: 1 })`); tanpa proyek menuju empty state layar itu sendiri. Badge Persetujuan palsu (angka 2) dihapus untuk sesi valid.
- Tanpa proyek, tiap item sidebar punya tujuan empty state sendiri: Ruang Kerja ke `/ruang-kerja`, Persetujuan ke `/persetujuan`, Riwayat ke `/riwayat`. Sebelumnya ketiganya jatuh ke `/ruang-kerja`, sehingga klik Persetujuan/Riwayat mendarat di Ruang Kerja.
- Rute baru `/ruang-kerja`, `/persetujuan`, dan `/riwayat` memakai kartu bersama `EmptyStatePanel` dengan satu CTA ke `/projects/new`; semuanya sudah terlindungi middleware dan `PROTECTED_PREFIXES`.
- `ApprovalView`, `HistoryView`, dan `LiveTrackingView` sudah tidak memaksa demo lewat gating server-side #61; tidak diubah lagi di sini.
- Kontrak API tidak berubah (murni frontend).

### Berkas

| Berkas | Perubahan |
|---|---|
| `frontend/src/lib/auth/guards.ts` | Tambah `resolveDemoMode` |
| `frontend/src/components/workspace/WorkspaceView.tsx` | Mode efektif untuk Ruang Kerja |
| `frontend/src/lib/new-project/useCreateProjectForm.ts` | Klien nyata untuk sesi valid |
| `frontend/src/lib/layout/nav.ts` | Helper murni target tautan sidebar |
| `frontend/src/components/layout/MainNav.tsx` | Tautan sesi-aware + proyek terakhir |
| `frontend/src/app/ruang-kerja/page.tsx`, `frontend/src/components/workspace/EmptyWorkspaceView.tsx` | Empty state Ruang Kerja |
| `frontend/src/components/empty/EmptyStatePanel.tsx` | Kartu empty state bersama |
| `frontend/src/app/persetujuan/page.tsx`, `frontend/src/components/approvals/EmptyApprovalsState.tsx` | Empty state Persetujuan |
| `frontend/src/app/riwayat/page.tsx`, `frontend/src/components/history/EmptyHistoryState.tsx` | Empty state Riwayat |
| `frontend/src/lib/auth/guards.test.ts`, `frontend/src/lib/layout/nav.test.ts` | Uji baru (gagal sebelum, lulus sesudah) |

### Perbaikan Halangan Akun Baru (21 Des 2026, PR #67)

- `frontend/src/lib/auth/demoAccounts.ts`: tipe dipisah menjadi `LoginAccount` (email, label, tanpa kata sandi) dan `DemoAccount` (dengan kata sandi dari env). `saveRegisteredAccount` tidak menerima kata sandi; `readRegisteredAccounts` membuang kata sandi warisan dari localStorage dan menulis ulang data bersih. `listLoginAccounts` mengembalikan akun terdaftar tanpa kata sandi.
- `frontend/src/lib/auth/useRegisterForm.ts`: pendaftaran menyimpan `{email, label}` saja. `LoginView.tsx`/`AccountPicker.tsx` memakai `LoginAccount`; "Set Akun" untuk akun terdaftar hanya mengisi email dan pengguna mengetik kata sandi sendiri. Akun demo dari `NEXT_PUBLIC_DEMO_ACCOUNTS` tetap mengisi keduanya.
- `frontend/src/components/new-project/RulesetNotice.tsx`: pesan pustaka aturan kosong mengarahkan ke `make seed-demo` (bukan unggah panduan yang melingkar) dan menambah tombol "Muat ulang".
- Keputusan operasional: seed ruleset wajib. Sebelum menguji Buat Proyek dengan akun baru di lingkungan lokal, jalankan `make seed-demo` agar ruleset aktif tersedia. `make dev` tetap hanya migrasi.
- Halangan yang tersisa bukan bug akun baru: unggah dokumen ditolak `403 DATA_POLICY_RESTRICTED` saat `LLM_DATA_POLICY=synthetic_only`. Run baru tidak lagi berhenti di `queued`: irisan vertikal §14 sudah menjalankan `check_numbers` + `crosscheck_citations` lalu berhenti di `awaiting_approval`; node §7.3 lainnya masih menyusul.
- Uji: `demoAccounts.test.ts` gagal 6/9 sebelum perbaikan; sesudahnya `npm test` 254 lulus, `npm run lint`, `npx tsc --noEmit`, dan `npm run build` hijau.

### Pemilihan Jenis Proposal lalu Skema (21 Des 2026, PR #69)

- Mengganti alur #68 yang membatasi jenis mengikuti skema. Pengguna sekarang memilih **Jenis Proposal** lebih dulu; dropdown **Skema Proposal** hanya menampilkan skema untuk jenis tersebut. Memilih skema tidak lagi mengubah jenis.
- Modul murni `frontend/src/lib/new-project/proposalTypes.ts`: `schemesForProposalType(rulesets, proposalType)` menyaring skema per jenis; `availableProposalTypes(rulesets)` mengembalikan jenis yang punya minimal satu skema dalam urutan baku; `resolveSchemeCode(current, schemes)` mempertahankan skema yang cocok, memilih skema pertama bila jenis berganti, atau string kosong bila tidak ada skema.
- `useCreateProjectForm` menurunkan `schemeCode` dari `values.proposalType` dan daftar skema terfilter, mengekspos `schemes` serta `availableProposalTypes`, dan tidak pernah menimpa `proposalType` saat skema dipilih.
- `ProjectInfoSection`: dropdown Jenis hanya menampilkan jenis yang punya skema (jenis terpilih saat ini tetap ditampilkan agar dropdown tidak macet); dropdown Skema memakai `schemes`; jika kosong tampil opsi nonaktif "Belum ada skema untuk jenis ini". `RulesetNotice` membedakan pustaka aturan kosong (arahkan ke `make seed-demo`) dari jenis tanpa skema (catatan "Belum ada skema untuk jenis proposal yang dipilih").
- Uji: `proposalTypes.test.ts` gagal sebelum modul ada; sesudahnya 8 uji lulus, total `npm test` 262 lulus, `npm run lint`, `npx tsc --noEmit`, dan `npm run build` hijau.
- Tidak ada perubahan kontrak API maupun backend.

---

## 13. Integrasi Model AI (ReasoningProvider, plan_work, build_proposals)

**Status**: ✅ Selesai untuk Tahap 1+2 (21 Des 2026); PR #64 sudah digabung. Finalisasi penyedia Qwen4 35B-A3B (21 Des 2026) pada cabang `chore/penyedia-qwen4`.

### Ringkasan Keputusan

- Lapisan `ReasoningProvider` di `backend/app/services/reasoning.py` memanggil penyedia kompatibel OpenAI (`{LLM_BASE_URL}/chat/completions`) lewat `httpx` langsung, tanpa dependensi SDK baru. Penyedia tahap gratis yang dipilih: NVIDIA NIM dengan model `qwen/qwen4-35b-a3b` pada `LLM_BASE_URL=https://integrate.api.nvidia.com/v1`; `LLM_DATA_POLICY=synthetic_only` untuk data dummy, data asli menunggu penyedia berbayar `no_training`.
- Smoke test 21 Des 2026 memakai kunci uji lokal: panggilan aritmetika mengembalikan jawaban benar dan `complete_json` mengembalikan objek JSON yang valid. Kunci tidak pernah dicetak, di-commit, atau ditulis ke log.
- `ReasoningProvider.complete` mengembalikan `None` saat transport/HTTP gagal dan tidak pernah menulis isi pesan ke log; `complete_json` melepas pagar kode dan mem-parse JSON. Pabrik `build_reasoning_provider(settings)` dan `build_rule_extraction_provider(settings)` mengembalikan `None` bila `LLM_BASE_URL`/`LLM_API_KEY`/`LLM_MODEL` belum lengkap.
- `post_json` ditambahkan di `app/services/http.py` dan memakai ulang aturan coba ulang, `Retry-After`, serta pemetaan `UpstreamError` yang sama dengan `request_json`.
- `LLMRuleExtractionProvider` menjadi adaptor `RuleExtractionProvider` untuk `build_checklist`; validasi baris tetap memakai `_rules_from_provider_rows` (kode `^[A-Z][A-Z0-9_]{2,63}$`, kategori/metode/severity enum, `params` objek, `guide_page` int atau null). Kegagalan transport/JSON dipetakan ke `ToolError(PARSE_FAILED)`; daftar kosong menghasilkan `[]`.
- Node `plan_work` bersifat fill-only: hanya menulis `Run.plan` bila masih kosong/null, dengan struktur deterministik `{step, action, label, status}` dari langkah kanonik §7.3. Model hanya boleh mengusulkan label untuk action yang dikenal; label kosong/tidak valid diabaikan. Event `plan` membawa payload `{"plan": [...]}`.
- Node `build_proposals` bersifat fill-only untuk temuan `open` yang `proposal`-nya masih kosong; usulan model wajib lolos `validate_edit_payload` (lima aksi §6.11) atau dibiarkan kosong. Tanpa provider, node no-op. Node tidak menulis `approvals` maupun audit.
- Graf menjadi `load_context → plan_work → build_proposals → route_after_load`; cabang `final_approval` (interrupt) dan `execute_revisions` tidak berubah. Seluruh uji gerbang Persetujuan Final tetap lulus tanpa modifikasi.
- Tidak ada perubahan kontrak API dan tidak ada perubahan frontend.

### Berkas

| Berkas | Perubahan |
|---|---|
| `backend/app/config.py` | Medan `llm_base_url`, `llm_api_key`, `llm_model`, `llm_timeout_seconds`; properti `llm_enabled` |
| `backend/app/services/http.py` | `post_json` dan pembantu `_request_json`/`_send_request` |
| `backend/app/services/reasoning.py` | `ReasoningProvider`, `parse_json_content`, `LLMRuleExtractionProvider`, pabrik provider |
| `backend/app/agent/graph.py` | Node `plan_work`, `build_proposals`; parameter `reasoning_provider`; state `plan`, `proposals` |
| `backend/app/main.py` | Menyuntikkan `build_reasoning_provider(resolved)` ke graf |
| `backend/.env.example` | `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS` |
| `fixtures/llm/` | Tiga rekaman respons chat completions sintetis |
| `backend/tests/test_reasoning.py`, `test_agent_ai_nodes.py`, `test_http.py`, `test_build_checklist.py` | Uji deterministik tanpa jaringan |

### Pengujian

- Uji target gabungan (gerbang, revisi, kirim, run API, reasoning, http, checklist, node AI): 98 lulus.
- Suite backend penuh: 355 lulus, 2 dilewati, 1 gagal pre-existing di `tests/test_monitoring.py::test_run_now_membuat_alert_dan_mengembalikan_angka` (tidak terkait perubahan ini).
- `uv run ruff check .` dan `uv run ruff format --check .`: hijau.

### Celah yang Diketahui

- Node pemeriksaan §7.3 lainnya (`ensure_ruleset`, `read_and_measure`, `verify_references`, `find_replacement`, `finalize_audit`) belum tersambung ke graf produksi. `run_deterministic_checks` dan `triage_and_score` sudah tersambung lewat irisan vertikal §14.
- `build_checklist` belum memiliki pemanggil produksi; pabrik `build_rule_extraction_provider` adalah titik sambungnya.
- URL dasar inferensi NVIDIA NIM dan model `qwen/qwen4-35b-a3b` sudah dikonfirmasi lewat smoke test; penyedia berbayar `no_training` untuk data asli masih perlu dipilih.
- `LLM_DATA_POLICY=synthetic_only` tetap menutup unggahan dokumen; data asli memerlukan penyedia berbayar dengan `no_training`.

---

## 14. Irisan Vertikal Eksekusi Run (pemicu, cek deterministik, triase)

**Status**: ✅ Selesai (21 Des 2026) pada cabang `feat/eksekusi-run-iris-vertikal`.

### Ringkasan Keputusan

- `POST /projects/{id}/runs` tetap mengembalikan `202 queued`, lalu menjadwalkan graf LangGraph di latar belakang (`asyncio.create_task`) setelah commit. Referensi tugas disimpan di `app.state.background_tasks` supaya tidak terkumpul oleh GC.
- Jalur graf baru: `load_context → plan_work → route_after_plan`. Run baru (`queued`) melewati `run_deterministic_checks → triage_and_score → build_proposals → final_approval`; run `awaiting_approval` (jalur resume/uji) tetap melewati `build_proposals` lama sehingga invarian gerbang tidak berubah.
- Node `run_deterministic_checks` menjalankan `crosscheck_citations` dan `check_numbers` terhadap draf run, mencatat event `status`, `tool_call`, `tool_result`, dan `finding`, lalu menyimpan keluaran ke tabel `findings` lewat `services/finding_store.py`. Tanpa jaringan dan tanpa model AI.
- `triage_and_score` dihitung dari temuan di DB (`persist_triage_scores`), memindahkan proyek `checking` ke `needs_revision` bila ada temuan, menutup rencana (`done`/`skipped`, `final_approval` berjalan), lalu memindahkan run ke `awaiting_approval` dan mencatat event `plan`, `status`, dan `gate`.
- Kegagalan graf dicatat sebagai run `failed` beserta event `error` dan `status` oleh `services/agent_runner.py`; isi proposal tidak pernah ditulis ke log.
- Risiko yatim: bila proses mati saat tugas latar berjalan, run bisa tertinggal di `running`. Pengawas/worker antrean masih menjadi pekerjaan susulan.
- Kontrak API tidak berubah; hanya perilaku event dan status run yang sekarang benar-benar terjadi.

### Berkas

| Berkas | Perubahan |
|---|---|
| `backend/app/api/routes/projects.py` | Penjadwalan graf setelah commit di `start_project_run` |
| `backend/app/services/agent_runner.py` | `execute_run_graph`, `mark_run_failed`, `schedule_run_graph` |
| `backend/app/agent/nodes/deterministic.py` | Node `run_deterministic_checks` + pencatatan event alat/temuan |
| `backend/app/agent/nodes/triage.py` | `triage_run`, `to_finding_draft`, penutupan rencana |
| `backend/app/agent/graph.py` | Node dan rute `run_deterministic_checks`, `triage_and_score` |
| `backend/app/services/finding_store.py` | Persistensi temuan alat ke tabel `findings` |
| `backend/app/main.py` | `app.state.background_tasks` |
| `backend/tests/test_run_pipeline_slice.py` | Uji irisan vertikal (pemicu, temuan, triase) |
| `backend/tests/test_buat_proyek.py` | Penyesuaian uji mulai run ke perilaku baru |

### Pengujian

- `uv run pytest tests/test_run_pipeline_slice.py tests/test_buat_proyek.py`: lulus.
- Suite backend penuh: 359 lulus, 2 dilewati.
- `uv run ruff check .` dan `uv run ruff format --check .`: hijau.

### Fase 0: Perbaikan Status Rencana Kerja (21 Des 2026)

**Gejala**: setelah run irisan selesai, Ruang Kerja menampilkan "0 dari 11 selesai" dan langkah 1–10 berlabel "Dilewati", seolah agen tidak bekerja, padahal temuan tercatat dan run mencapai `awaiting_approval`.

**Akar masalah**: node `run_deterministic_checks` tidak pernah menulis `run.plan`, sehingga langkah alat tidak pernah ditandai `done`; `_finalize_plan` lalu menimpa semua langkah non-`done` menjadi `skipped`.

**Perbaikan**:

- `backend/app/agent/nodes/deterministic.py`: helper `_mark_plan_step` menandai langkah plan saat alat dipanggil (`running`), sukses (`done`), gagal/dilewati (`skipped`), disertai event `plan`. `check_numbers` tanpa `ruleset_id` ditandai `skipped`.
- `backend/app/agent/nodes/triage.py::_finalize_plan`: mempertahankan langkah `done`/`skipped` yang sudah ditetapkan node; hanya `final_approval` dipaksa `running`.
- Hasil: langkah `crosscheck_citations` dan `check_numbers` tampil "selesai"; langkah yang belum dijalankan pada irisan ini tetap jujur "Dilewati".

**Pengujian**: `test_langkah_alat_yang_jalan_ditandai_done_di_rencana` dan `test_check_numbers_tanpa_ruleset_ditandai_skipped` (gagal sebelum, lulus sesudah). Suite backend penuh 361 lulus, 2 dilewati; regresi gerbang (final approval, write revision, node AI, buat proyek, triase, memori versi) 84 lulus; `ruff check` + `ruff format --check` hijau; smoke end-to-end via ASGI menampilkan rencana benar.

**Catatan fase**: ini hanya perbaikan tampilan status untuk irisan 2 alat. Pipeline penuh (langkah 1–4, 7–10 benar-benar berjalan) adalah Fase 1–3 yang menyusul setelah konfirmasi.

---

## 15. Endpoint Temuan §5.7 (rincian bukti di Ruang Kerja)

**Status**: ✅ Selesai (21 Des 2026). Tugas terpisah dari Fase 1–3; bukan bagian pipeline agen.

**Gejala**: kartu temuan di Ruang Kerja menampilkan "Ringkasan persetujuan · rincian bukti belum tersedia" alih-alih halaman bukti dan label keyakinan.

**Akar masalah**: backend belum mengimplementasikan `GET /runs/{id}/findings` dan `GET /findings/{id}` (kontrak §5.7 sudah ada). Frontend (`loadLiveFindings`) mencoba endpoint itu; saat `404` ia jatuh ke ringkasan `GET /runs/{id}/approvals`.

**Perbaikan (backend saja; frontend tidak berubah)**:

- `backend/app/services/finding_store.py`: `finding_payload(row)` (bentuk §5.7, `excerpt` ikut untuk pemilik) dan `load_run_findings(...)` dengan filter `severity`/`status`/`confidence`, paginasi, dan urutan penggugur-dulu lalu `created_at`.
- `backend/app/api/routes/runs.py`: `GET /runs/{run_id}/findings` (akses pemilik via `_load_run`/`ensure_run_access`; parameter kueri bergaya `Annotated` agar lolos ruff B008).
- `backend/app/api/routes/findings.py` (baru): `GET /findings/{finding_id}` (akses pemilik temuan→run→proyek; `404` bila tak ada).
- `backend/app/main.py`: mendaftarkan router `findings`.
- Begitu endpoint hidup, fallback frontend otomatis hilang tanpa perubahan kode frontend.

**Pengujian**: `backend/tests/test_findings_api.py` (9 uji: bentuk+bukti, urutan, filter, paginasi, `404`, `403`, tunggal) — gagal sebelum, lulus sesudah. Suite backend penuh 370 lulus, 2 dilewati; `make check` hijau (frontend 262 + build); smoke hidup mengembalikan 4 temuan dengan excerpt/keyakinan dan filter+paginasi bekerja.

**Catatan data**: `guide_page`/`draft_page` dapat `null` bila ruleset tidak memuat aturan ber-`guide_page` atau kutipan DOCX (tanpa nomor halaman, §6.5). Frontend menanganinya ("Tidak disebutkan"/"Seluruh draf"); itu kualitas data ruleset, bukan cacat endpoint. `excerpt` hanya ditampilkan ke pemilik; tautan baca-saja tetap menyembunyikannya.

---

## 16. Fase 1 — Pemeriksaan Deterministik Lokal (langkah 1–4)

**Status**: ✅ Selesai (22 Des 2026). Bertahap 1a–1d, konfirmasi tiap sub-tahap. Celah wiring `build_checklist` ditutup pada 22 Des 2026.

**Tujuan**: run baru menjalankan `read_document → measure_format → build_checklist → check_compliance` sehingga langkah plan 1–4 ditandai "selesai" (bersama 5–6 dari Fase 0 → "6 dari 11 selesai"). Deterministik, tanpa jaringan, tanpa model AI.

**Keputusan desain (disetujui)**: D1 `read_document` conformant-minimal (tabel lengkap ditunda); D2 `check_compliance` memetakan aturan format via kode/params ke keluaran `measure_format` (aturan angka/sitasi/model dilewati); D3 `ensure_ruleset` pakai ruleset cache lalu `_latest_guide`, gagal dengan event jujur.

| Sub | Isi | Status |
|---|---|---|
| 1a | Alat `read_document` (§6.1) + uji | ✅ Selesai |
| 1b | Alat `check_compliance` (§6.4) + uji | ✅ Selesai |
| 1c | Node `ensure_ruleset` + `read_and_measure` + graf + penandaan langkah | ✅ Selesai |
| 1d | Uji integrasi (langkah 1–6 done) + smoke hidup | ✅ Selesai (menyertai 1c) |

### Sub-tahap 1a — Alat `read_document` (21 Des 2026)

- `backend/app/tools/read_document.py`: `read_document(document_id, session, resolve)` mengembalikan amplop §6.0 dengan data §6.1 (`format`, `page_count`, `text{characters,words}`, `sections[]`, `tables[]`, `headings[]`, `warnings[]`). DOCX via `python-docx` (heading dari gaya, bagian dari `w:sectPr`, `page_count` dari `docProps/app.xml`); PDF via `pdfplumber` (satu bagian per halaman, tanpa heading/tabel + peringatan). Efek samping menyimpan `documents.parsed_json` + `page_count`; identitas non-UUID (uji terisolasi) dilewati tanpa galat.
- `backend/tests/test_read_document.py`: 9 uji (struktur DOCX, `page_count` dari docprops, deteksi heading berlevel, penyimpanan `parsed_json`/`page_count`, struktur PDF + jumlah halaman, id kosong, berkas hilang, format tak didukung, identitas non-UUID). Tanpa jaringan.
- **Pengujian**: 9 lulus; suite backend penuh 379 lulus, 2 dilewati; `make check` hijau (frontend 262 + build). Alat baru — uji gagal sebelum ada modul (impor), lulus sesudah.

### Sub-tahap 1b — Alat `check_compliance` (21 Des 2026)

- `backend/app/services/compliance.py`: `check_format_compliance(rules, measurements)` membandingkan aturan berkategori `format` dengan keluaran `measure_format`. Aturan `model` dan non-format (angka/sitasi/administratif) dilewati beserta alasan; `MAX_TITLE_WORDS` belum didukung (butuh judul). Satu aturan → maksimal satu temuan. Temuan format memakai `evidence.excerpt=None` dan `draft_locator` menunjuk bagian; proposal isi bila ada aksi revisi padan (`set_margin`/`set_font_family`/`set_font_size`/`set_line_spacing`), `None` untuk ukuran halaman/jumlah halaman.
- `backend/app/tools/check_compliance.py`: `check_compliance(document_id, ruleset_id, session, resolve, measurements=None)` — muat aturan, pakai `measurements` yang disuntik atau panggil `measure_format` internal (via thread), amplop §6.0.
- `backend/tests/test_check_compliance.py`: 14 uji (10 layanan murni + 4 alat). Tanpa jaringan.
- **Pengujian**: 14 lulus (merah sebelum modul ada, hijau sesudah); suite backend penuh 393 lulus, 2 dilewati; `make check` hijau (frontend 262 + build).
- **Catatan**: temuan kepatuhan belum dipersisten ke tabel `findings` dan langkah plan belum ditandai — itu tugas 1c (node + graf).

### Sub-tahap 1c + 1d — Node graf + integrasi (21 Des 2026)

- `backend/app/agent/nodes/deterministic.py`: node `ensure_ruleset` (menandai run `running` sekali + langkah `build_checklist`), `read_and_measure` (`read_document` + `measure_format`, meneruskan pengukuran), dan `_run_compliance` (memanggil `check_compliance` dengan pengukuran, mempersist temuan via `compliance_finding_items`). `run_deterministic_checks` kini menjalankan kepatuhan → sitasi → angka. `_begin_run dipecah menjadi `_mark_run_running` + `_load_check_context` agar event `running` tidak ganda.
- `backend/app/agent/graph.py`: node `ensure_ruleset` → `read_and_measure` → `run_deterministic_checks`; `route_after_plan` (run `queued`) mengarah ke `ensure_ruleset`; state menambah `measurements`. Jalur `awaiting_approval` (resume) tidak berubah.
- `backend/app/services/finding_store.py`: `compliance_finding_items`.
- **Hasil terverifikasi (smoke hidup ASGI)**: run nyata mencapai `awaiting_approval` dengan rencana **langkah 1–6 `done`** ("6 dari 11 selesai"), 7–10 `skipped`, 11 `running`; fixture landscape memunculkan temuan `PAPER_SIZE` tergugu tersimpan; readiness 80.
- **Uji**: `test_run_pipeline_slice.py` diperbarui (langkah 1–4 kini `done`; sebelumnya pada Fase 0 masih `skipped` — perubahan perilaku sah karena 1c menjalankannya) + 2 uji baru (persistensi temuan kepatuhan; tanpa ruleset → `build_checklist`/`check_compliance` `skipped`). Suite backend penuh 395 lulus, 2 dilewati; `make check` hijau.
- **Penyederhanaan yang dicatat (bukan pengurangan diam-diam)**: `ensure_ruleset` **belum** memanggil alat `build_checklist` untuk membangun ruleset dari panduan. Ruleset yang sudah dipilih saat run dimulai (frontend selalu mengirim `ruleset_id`) ditandai `build_checklist` selesai; tanpa `ruleset_id` langkah ditandai `skipped` dengan jujur. Membangun ruleset dari panduan (`build_checklist` + `_latest_guide`) adalah penyempurnaan susulan.

### Penutup celah `build_checklist` (22 Des 2026)

- `backend/app/agent/nodes/deterministic.py`: `_latest_guide` memilih dokumen `guide` terbaru proyek; `_build_ruleset` menyusun payload `build_checklist` (skema, institusi, tahun WIB dari tenggat, jenis proposal, `guide_document_id`) dan menyelesaikan path panduan lewat `resolve_storage_path`. `ensure_ruleset` memanggilnya hanya bila `run.ruleset_id` kosong; gagal/tanpa panduan tetap `skipped` dengan jujur. Ekstraksi tabel deterministik, tanpa model AI.
- `backend/app/agent/graph.py`: node `ensure_ruleset` meneruskan `storage_root` agar panduan dapat dibaca.
- `backend/tests/test_buat_proyek.py`: uji `test_mulai_run_tanpa_ruleset_membangun_ruleset_dari_panduan` — run tanpa `ruleset_id` membangun ruleset dari panduan; `build_checklist` + `check_compliance` `done`.
- `backend/tests/test_run_pipeline_slice.py`: uji pemicu run memakai tahun ruleset dari tahun tenggat (WIB), bukan tahun jam sekarang — uji lama gagal saat tenggat melewati pergantian tahun (bukan akibat perubahan ini).
- **Pengujian**: suite backend penuh 396 lulus, 2 dilewati; `ruff check`/`ruff format --check` hijau.
- **Status Fase 1**: ✅ Selesai. Celah wiring `build_checklist` tertutup.

---

## 17. Fase 2 — Verifikasi Referensi (langkah 7–9)

**Status**: ◐ Berjalan (22 Des 2026). Dieksekusi bertahap 2a–2d, konfirmasi tiap sub-bagian.

**Tujuan**: langkah 7–9 (`crosscheck_citations` sudah ada; verifikasi referensi) berjalan nyata lewat tiga alat metadata `query_crossref`/`query_openalex`/`query_doaj` (§6.7–6.9), ingest daftar pustaka, lalu penandaan langkah plan berdasarkan sumber yang benar-benar ditanya (D2). Data sintetis/fiktif menghasilkan status `review` (tidak ditemukan bukan palsu).

**Keputusan (terkunci)**:
- **D1**: alat §6.7–6.9 dibangun sebagai pembungkus amplop §6.0 di atas klien metadata; rantai `verify_reference` memakai alat lewat adapter.
- **D2**: `query_crossref` → langkah 7 `done` (selalu dicoba); `query_openalex`/`query_doaj` `done` hanya bila ada referensi yang perlu lanjut, else `skipped`.
- **D3**: node `verify_references` menurunkan ulang bibliography via `crosscheck_citations` agar mandiri.

| Sub | Isi | Status |
|---|---|---|
| 2a | Config OpenAlex + builder klien metadata + alat `query_*` + uji unit (klien mock/tape) | ✅ Selesai (22 Des) |
| 2b | Ingest bibliography + adapter alat→`verify_reference` + node `verify_references` | ✅ Selesai (22 Des) |
| 2c | Wiring graf `run_deterministic_checks → verify_references → triage_and_score` + injeksi klien | ✅ Selesai (22 Des) |
| 2d | Uji integrasi (tape fixtures) + smoke + `make check` | ✅ Selesai (22 Des) |

### Sub-tahap 2a — Alat `query_crossref`/`query_openalex`/`query_doaj` (22 Des 2026)

- `backend/app/config.py`: membaca `OPENALEX_MAILTO` dan `OPENALEX_API_KEY` (sudah ada di `.env.example`).
- `backend/app/services/monitoring.py`: `build_openalex_client`, `build_doaj_client`, `build_metadata_clients` (cache metadata bersama lewat `build_default_cache`).
- `backend/app/tools/query_crossref.py`, `query_openalex.py`, `query_doaj.py`: pembungkus amplop §6.0 di atas klien; memvalidasi objek payload, memfilter kunci yang dikenal per sumber, memetakan `UpstreamError` ke kode kontrak (`UPSTREAM_*`, `retryable`) dan `ValueError` ke `INVALID_INPUT`.
- `backend/tests/test_query_tools.py`: 12 uji tanpa jaringan (builder merangkai mailto/kunci/cache; sukses DOI ketiga sumber lewat tape fixtures; input invalid; gangguan upstream terpetakan).
- **Pengujian**: suite backend penuh 408 lulus, 2 dilewati; `ruff check`/`ruff format --check` hijau.

### Sub-tahap 2b — Ingest, adaptor alat, node `verify_references` (22 Des 2026)

- `backend/app/services/reference_ingest.py`: `queries_from_bibliography` murni — memetakan entri `bibliography` §6.5 ke `ReferenceQuery` (authors digabung, tahun non-bulat/boolean ditolak, journal eksplisit didahulukan atau diambil dari sisa teks setelah judul sebelum koma/volume; entri tanpa teks dilewati). Tanpa jaringan/database.
- `backend/app/services/reference_tools.py`: `ToolSourceClient` membuka amplop §6.0 alat `query_*` lewat alat (bukan klien langsung) dan memetakan galat ke `UpstreamError`; `build_source_clients` menautkan ketiga alat ke klien masing-masing via `functools.partial`.
- `backend/app/agent/nodes/references.py`: node `verify_references` menurunkan ulang pustaka lewat `crosscheck_citations` (D3), menjalankan `verify_reference` dengan adaptor alat, menyimpan hasil via `save_outcome` (dedupe DOI/hash), mencatat event `tool_call`/`tool_result` per sumber yang benar-benar ditanya, dan menandai langkah 7–9: sumber yang ditanya `done`, lainnya `skipped` (D2). Tanpa pustaka → semua langkah `skipped` jujur.
- `backend/app/agent/nodes/deterministic.py`: `_load_check_context` mengembalikan `project_id` untuk penyimpanan referensi.
- **Uji**: `test_reference_ingest.py` (4), `test_reference_tools.py` (4), `test_verify_references_node.py` (4, memakai rekaman `fixtures/api/references/responses.json` lewat transport palsu). Kasus ditutup: hanya Crossref → OpenAlex/DOAJ `skipped`; rantai penuh DOI yang fallback ke DOAJ; artikel ditarik `problem`; tidak ditemukan `review`; tanpa pustaka semua `skipped`.
- **Catatan keterbatasan (jujur)**: entri pustaka hasil lintas-cek tanpa DOI hanya punya judul; rantai tetap mencoba Crossref → OpenAlex → DOAJ. Jurnal diekstrak heuristik dari teks setelah judul, sehingga bila format entri tidak lazim, status konservatif `review`.
- **Pengujian**: suite backend penuh 420 lulus, 2 dilewati; `ruff check`/`ruff format --check` hijau.

### Sub-tahap 2c — Wiring graf dan injeksi klien metadata (22 Des 2026)

- `backend/app/agent/graph.py`: node `verify_references_node` di antara `run_deterministic_checks` dan `triage_and_score`. `build_agent_graph` menerima parameter opsional `crossref`, `openalex`, `doaj`; bila salah satu tidak diinjeksi, node tidak memanggil jaringan dan langkah 7–9 ditutup jujur `skipped` oleh triase.
- `backend/app/main.py`: memakai `build_metadata_clients(resolved)` untuk Crossref, OpenAlex, dan DOAJ; menaruh ketiganya di `app.state`; menginjeksikannya ke `build_agent_graph`; menutup ketiga klien saat shutdown.
- **Uji**: `test_aplikasi_membangun_kelengkapan_klien_metadata` dan `test_graf_meneruskan_klien_metadata_ke_verifikasi_referensi` di `tests/test_run_pipeline_slice.py` (palsu, tanpa jaringan). Suite backend penuh 422 lulus, 2 dilewati; `ruff check`/`ruff format --check` hijau.

### Sub-tahap 2d — Uji integrasi graf + smoke end-to-end (22 Des 2026)

- `backend/tests/test_verify_references_node.py` menambah dua uji integrasi graf penuh (tape `fixtures/api/references/responses.json` lewat transport palsu):
  - `test_graf_verifikasi_referensi_crossref_saja_menghentikan_di_persetujuan`: run queued → pipeline lengkap berhenti di Persetujuan Final; referensi DOI terverifikasi via Crossref; rencana `query_crossref` `done`, `query_openalex`/`query_doaj` `skipped`, `final_approval` `running`.
  - `test_graf_verifikasi_referensi_rantai_penuh_menandai_semua_sumber`: tiga referensi dengan hasil `verified` via DOAJ, `problem` (artikel ditarik), `review` (tidak ditemukan); ketiga langkah sumber `done`.
- **Pengujian**: suite backend penuh `424 passed, 2 skipped`; `ruff check`/`ruff format --check` hijau; `make check` hijau. Semua uji tanpa jaringan/model AI.

---

## 18. Fase 3 — Beri Otak pada Agen (event `thought`, rencana berbasis goal, `find_replacement`, ekstraksi model)

**Status**: ✅ Selesai (22 Des 2026). Dieksekusi per tugas: Tugas 4 → 1 → 2 → 3 → 5 (satu PR per tugas).

**Tujuan**: memindahkan titik keputusan ke LLM tanpa mengubah sifat deterministik alat, tanpa menembus gerbang Persetujuan Final, dan dengan fallback deterministik yang terlihat.

### Tugas 4 — Event `thought` (22 Des 2026)

- `backend/app/db/models.py`: `RunEventType.THOUGHT = "thought"` (aditif).
- `backend/app/services/run_events.py`: `emit_thought(session, run, source=, summary=, planner=)` merekam event `thought` lewat `record_event`; `summary` bebas isi proposal, `planner` `"model"` atau `"fallback_deterministic"`.
- `backend/app/agent/graph.py`: node `plan_work` dan `build_proposals` memanggil `emit_thought` sebelum event `plan`/`tool_result` terkait; jalur tanpa model tetap merekam `thought` fallback dengan alasan.
- `frontend/src/lib/api/types.ts`: `"thought"` ditambah ke `RunEventType`.
- `frontend/src/lib/tracking/reducer.ts`: event `thought` dicatat ke trace sebagai `info` (default tak dikenal tidak crash).
- `frontend/src/components/tracking/TraceLog.tsx`: tag `PENALARAN` dan gaya miring warna `primary` berbeda dari `tool_call`.
- `fixtures/api/tracking/demo_run.json`: tiga event `thought` contoh di mode demo.
- **Uji**: `test_agent_ai_nodes.py` +3 uji (thought sebelum plan, fallback tanpa provider, thought build_proposals); `reducer.test.ts` +1 uji (thought tanpa crash). Suite backend 427 lulus, 2 dilewati; frontend 263 lulus; `make check` hijau.
- **Kontrak**: 1.0.25 (aditif) di `docs/KONTRAK_API.md` §3, §5.6, §13.

### Tugas 1 — Rencana kerja berbasis `goal` (22 Des 2026)

- `backend/app/tools/__init__.py`: katalog 12 alat (`TOOL_CATALOG`, `TOOL_NAMES`) berisi nama, label, deskripsi satu kalimat, sifat deterministik/jaringan/berkas.
- `backend/app/agent/prompts/plan_prompt.py`: prompt perencanaan baru dengan slot `goal`, `proposal_type`, `draft_format`, `deadline_wib`, `ruleset_summary`, `tool_catalog`, dan status pustaka; format JSON `steps` + `notes`.
- `backend/app/agent/utils/plan_validator.py`: validasi murni langkah model — action wajib anggota katalog atau `final_approval`, tanpa duplikat, `read_document` sebelum `measure_format`/pemeriksaan isi, `build_checklist` sebelum `check_compliance`, `query_*`/`find_replacement` hanya bila ada pustaka, `write_revision` setelah `final_approval`, `send_package` terakhir; langkah tidak valid dibuang dengan kode alasan.
- `backend/app/agent/nodes/plan.py`: node `plan_work` dipindah dari `graph.py`; memuat `goal` (`runs.goal` → `projects.goal` → default netral), deteksi pustaka dari referensi tersimpan atau daftar pustaka draf, memanggil model bila ada, fallback ke `CANONICAL_PLAN_STEPS` dengan event `plan` `{plan, planner: "fallback_deterministic", reason: "<kode>"}`; `PlanStep.reason` terisi alasan model dan kosong untuk fallback.
- `backend/app/agent/graph.py`: `AgentGraphState` memuat `goal`; `load_context` memuat goal; node `plan_work` memanggil modul baru.
- `backend/app/agent/state/__init__.py`: `PlanStep.reason` aditif.
- Frontend: `PlanStep.reason?: string` dan `normalizePlan` mempertahankan `reason` bila ada; uji reducer +1.
- `fixtures/llm/chat_plan.json`: rekaman respons rencana model format baru.
- **Uji**: `test_agent_ai_nodes.py` +4 uji dan 1 uji fallback diperluas (rencana model valid diterima, langkah tidak valid dibuang + log, tanpa provider fallback + event alasan, goal masuk prompt, urutan sumber goal). Semua tanpa jaringan/model AI.
- **Kontrak**: 1.0.26 (aditif) di `docs/KONTRAK_API.md` §3, §5.6, §7.1, §7.3, §13.

### Tugas 2 — Alat dan node `find_replacement` (22 Des 2026)

- `backend/app/tools/find_replacement.py`: alat §6.10 dengan amplop §6.0. Input `{reference_id, reason: not_found|retracted, limit 1–20 (default 5)}`; mencari Crossref (`mode=search`) dan OpenAlex (kueri judul) paralel dalam batas 20 detik total; kegagalan satu sumber ditoleransi; kandidat ditarik, duplikat, dan artikel asal dibuang; skor `metadata_match_score` 0–100 dari rapidfuzz (judul 70, penulis 10, jurnal 10, tahun 10); `none_found: true` saat kosong; tidak pernah mengarang sitasi.
- `backend/app/tools/envelope.py`: kode galat aditif `REFERENCE_NOT_FOUND`.
- `backend/app/db/models.py` + migrasi `0014_replacement_candidates.py`: kolom `references.replacement` JSONB nullable (usulan aditif, bukan perubahan identitas referensi).
- `backend/app/services/reference_store.py`: `reference_payload` mengekspos `replacement`.
- `backend/app/agent/nodes/find_replacement.py`: hanya memproses referensi `problem`; tanpa target atau tanpa klien metadata menandai langkah `skipped` dengan event `tool_result` jujur tanpa jaringan; menyimpan usulan per referensi tanpa mengubah `status`/`doi`/`raw_text`.
- `backend/app/agent/graph.py`: node `find_replacement` disisipkan antara `triage_and_score` dan `build_proposals`; `pending_approvals` dan payload interrupt Persetujuan Final membawa `replacement_proposals` aditif (informatif, bukan target keputusan/gerbang baru).
- **Uji**: `test_find_replacement.py` (5 uji: gabung dua sumber, `none_found`, buang ditarik, toleransi satu sumber gagal, masukan tidak valid/referensi tidak ada) dan `test_find_replacement_node.py` (4 uji: simpan usulan tanpa mengubah referensi, skip tanpa target, skip tanpa klien, payload Persetujuan Final). Semua tanpa jaringan/model AI.
- **Kontrak**: 1.0.27 (aditif) di `docs/KONTRAK_API.md` §3, §5.8, §5.9, §6.0, §6.10, §7.4, §13.

### Tugas 3 — Ekstraksi aturan via model (22 Des 2026)

- `backend/app/agent/nodes/deterministic.py`: `ensure_ruleset`/`_build_ruleset` meneruskan provider ekstraksi aturan ke `build_checklist`; provider dibuat dari `build_rule_extraction_provider(settings)` atau disuntik untuk uji. Hanya dipakai bila panduan tanpa tabel aturan.
- `backend/app/agent/graph.py`: `build_agent_graph` menerima `rule_extraction_provider` opsional (default dibangun dari `settings` di node) dan meneruskan `settings`/provider ke `ensure_ruleset`.
- `backend/app/services/rulesets.py`: aturan hasil model selalu dipaksa `check_method=model` dan `severity=catatan`; status `draft` dan `needs_human_review=true` dipertahankan.
- Event: `thought` sebelum `tool_call`; `tool_result` `build_checklist` membawa `extraction: "table" | "model" | "fallback"` dan `reason` saat fallback (`provider_not_configured`, `no_guide`, `model_call_failed`, `no_valid_rules`).
- **Uji**: `test_rule_extraction_node.py` (4 uji: jalur model, fallback tanpa provider, panduan bertabel tidak memanggil model, provider dibangun dari settings), `test_build_checklist.py` diperkuat (aturan model dipaksa model/catatan), `test_run_pipeline_slice.py` +1 uji penerusan settings/provider lewat graf. Semua tanpa jaringan/model AI.
- **Kontrak**: 1.0.28 (aditif) di `docs/KONTRAK_API.md` §6.3, §5.6 (payload event), §7.3, §13.

### Tugas 5 — Rapikan state & kesenjangan kontrak (22 Des 2026)

- `backend/app/agent/nodes/triage.py`: hapus fungsi mati `triage_and_score(state: AgentState)`; `triage_run` tetap satu-satunya jalur triase hidup.
- `backend/app/agent/nodes/__init__.py`: hapus ekspor `triage_and_score`.
- `backend/tests/test_triage.py`: 4 uji `triage_and_score` dipindah ke `triage_run` (skor 40, 45, 100, clamp 0; status `awaiting_approval`; event `plan`/`status`/`gate`); tambah uji `AgentState` sumber kebenaran dan `AgentGraphState` memuat `goal`.
- **Keputusan**: `finalize_audit` dan checkpointer PostgreSQL tidak diimplementasikan karena waktu terbatas. Graf memakai `InMemorySaver` dalam proses; tabel domain `runs`, `findings`, `references`, `approvals` adalah sumber kebenaran state dan keputusan. Kontrak §7.2/§7.3/§7.5 diselaraskan dengan kode.
- **Kontrak**: 1.0.29 di `docs/KONTRAK_API.md` §7.1, §7.2, §7.3, §7.5, §13.

| Sub | Isi | Status |
|---|---|---|
| 4 | Event `thought` (backend + frontend + demo + uji) | ✅ Selesai (22 Des) |
| 1 | Rencana kerja berbasis `goal` | ✅ Selesai (22 Des) |
| 2 | Alat `find_replacement` | ✅ Selesai (22 Des) |
| 3 | Sambungkan ekstraksi aturan via model | ✅ Selesai (22 Des) |
| 5 | Rapikan state & kesenjangan kontrak | ✅ Selesai (22 Des) |

---

## 19. Bagian A — Diagnosa dan Degradasi Model AI (22 Des 2026)

**Status**: ✅ Selesai (22 Des 2026).

**Keputusan**:
- `GET /api/v1/meta/llm` tanpa autentikasi dan `Cache-Control: no-store`; hanya memuat `configured`, `reachable`, `last_error`, `checked_at`.
- Health-check startup hanya bila provider tersedia: prompt `ping`, `max_tokens=1`, timeout maksimum 5 detik, tanpa retry.
- Panggilan model memakai timeout koneksi maksimum 5 detik, gagal cepat saat DNS/koneksi gagal, timeout baca `LLM_TIMEOUT_SECONDS`, dan maksimal 2 percobaan dengan jeda retry 1 detik.
- Degradasi dicatat sebagai event `status` aditif `{kind: "llm_degraded", degraded: true, code: ...}` tanpa medan `status`, idempoten satu kali per run. Kode galat hanya kode aman; prompt, isi respons, dan kunci API tidak pernah ditulis ke log/event.
- Badge frontend "Mode tanpa model AI" menyala saat event degradasi diterima atau provider tidak dikonfigurasi, dan hilang saat reset run berikutnya.

| Sub | Isi | Status |
|---|---|---|
| A1 | Health-check startup + endpoint `GET /meta/llm` | ✅ Selesai (22 Des) |
| A2 | Timeout koneksi terpisah, gagal cepat, retry model ≤ 2 | ✅ Selesai (22 Des) |
| A3 | Event degradasi non-fatal di plan/proposal/ruleset + uji | ✅ Selesai (22 Des) |
| A4 | Reducer `llmDegraded` + badge "Mode tanpa model AI" + uji | ✅ Selesai (22 Des) |
| A5 | Dokumentasi README, `.env.example`, kontrak 1.0.30 | ✅ Selesai (22 Des) |

---

## 20. Sprint A Alur Live End-to-End

**Status**: Selesai untuk backend (22 Des 2026); menunggu tinjauan APIP dan uji asap lintas perangkat.

### Ringkasan Keputusan

- Alur live: run `queued` diklaim worker menjadi `running`, pipeline pra-Persetujuan Final berjalan penuh, lalu run berhenti di `awaiting_approval` dengan event `gate {gate:1}` dan jeda graf `final_approval`. Worker tidak membuat baris `approvals`, revisi, atau artifact.
- Endpoint temuan `GET /runs/{run_id}/findings` dan `GET /findings/{finding_id}` tersedia (kontrak 1.0.x temuan).
- Enam alat kanonik baru: `read_document`, `check_compliance`, `query_crossref`, `query_openalex`, `query_doaj`, `find_replacement`, dengan layanan `document_structure`, `compliance`, dan uji deterministik tanpa jaringan.
- Worker `backend/app/services/job_worker.py` menjalankan 8 langkah rencana (`ensure_ruleset`, `read_and_measure`, `run_deterministic_checks`, `verify_references`, `triage_and_score`, `find_replacement`, `build_proposals`, `final_approval`), verifikasi referensi per entri, temuan + skor kesiapan, serta kegagalan berkode kontrak (`POLICY_VIOLATION`, `DOCUMENT_NOT_FOUND`, `RULESET_NOT_FOUND`, `UPSTREAM_*`, `INTERNAL`) dengan event dan audit `run.failed`.
- Checkpointer: `AsyncPostgresSaver` dibuka di lifespan saat `DATABASE_URL` PostgreSQL (`setup()` otomatis, URL `postgresql+asyncpg://` dikonversi ke `postgresql://`); SQLite/uji memakai `InMemorySaver`. Dependensi baru: `langgraph-checkpoint-postgres` 3.0.5 (MIT), `psycopg` 3.3.10 dan `psycopg-pool` 3.3.4 (LGPL-3.0-only), `tzdata` 2026.6 (Apache-2.0), semuanya tercatat di `docs/LISENSI_DEPENDENSI.md`.
- Setting baru: `OPENALEX_MAILTO`, `OPENALEX_API_KEY`, `WORKER_ENABLED` (bawaan `false` setelah penggabungan dengan graf Fase 3; worker antrean opsional), `WORKER_POLL_SECONDS` (default `2`), terdokumentasi di `backend/.env.example` dan kontrak 1.0.31. Bawaan graf LangGraph 11 tahap yang dijadwalkan endpoint run menjadi eksekutor tunggal agar tidak ada pemrosesan ganda; worker antrean hanya aktif bila `WORKER_ENABLED=true` dan endpoint tidak menjadwalkan graf bersamaan.
- Seed demo: 18 aturan panduan per skema (selaras `fixtures/manifest.json`, halaman panduan 3), institusi `Universitas Contoh`, tahun ruleset dihitung dari tenggat WIB sehingga cocok dengan tahun proyek, draf DOCX sintetis `fixtures/drafts/proposal_fiktif_v1.docx` disalin ke penyimpanan dan tertaut sebagai `base_document_id`, serta `run.ruleset_id` terisi.
- Verifikasi: uji integrasi worker `backend/tests/test_job_worker.py` (alur `queued -> awaiting_approval`, idempotensi, pemilihan run terlama, kegagalan kontrak, lifespan), uji format/angka/sitasi, uji seed pada SQLite nyata, dan pemeriksaan `make check`.

---

## 21. PR A — Tanpa Tenggat, Tanpa Skema/Gaya Pustaka (24 Des 2026)

**Status**: ✅ Selesai dikerjakan (24 Des 2026); menunggu tinjauan APIP/TEGUH dan merge.

**Kontrak**: `1.0.32` (dari `1.0.31`) di `docs/KONTRAK_API.md`. **Migrasi**: `0015_proyek_tanpa_tenggat.py` (`projects.deadline_at` nullable).

### Ringkasan Keputusan

- Tenggat tidak lagi diwajibkan maupun ditampilkan UI; medan `deadline_at`, `deadline_label`, `days_remaining_wib`, `deadline_state` tetap dikirim untuk kompatibilitas dan bernilai `null` bila tanpa tenggat. Urutan daftar proyek menaruh tenggat `null` terakhir lalu `created_at` terbaru.
- Skema Proposal dan Gaya Penulisan Pustaka dihapus dari form; `POST /projects` menerima `scheme_code`/`scheme_name` string kosong dan `citation_style` default `auto`. Aturan dicocokkan lewat `proposal_type + institution + year` (plus `scheme_code` bila diisi); tahun kosong memakai tahun WIB saat ini. `build_checklist` dengan skema kosong memakai nama `Pustaka Aturan Umum {year}` dan tie-breaker deterministik.
- `crosscheck_citations` tetap mendukung `style=auto`; uji `_pick_style` APA/IEEE ditambahkan.
- Laporan PDF/paket menangani skema kosong; heading Persetujuan/Riwayat/Perbandingan/Tautan publik menyembunyikan atau memberi fallback saat skema kosong. Bagian 3 (modal hapus) dan 4 (stabilitas LLM) tidak termasuk PR ini dan dikerjakan di PR B.

### Verifikasi

- `make check` hijau: ruff check/format, backend `497 passed, 2 skipped`, ESLint, tsc, frontend `263 passed`, build Next.js sukses.
- Uji baru: pembuatan proyek tanpa skema/gaya/tenggat, pencocokan ruleset via jenis+institusi, peringatan jenis/tahun beda, run tanpa skema+tanpa panduan, cache checklist tanpa skema, `_pick_style` APA/IEEE, sorting tenggat `null` + `created_at`, readiness/share/plan prompt/meta worker null-safe, migrasi `deadline_at` nullable, validasi/submit/demo/fallback skema frontend.
- Invarian: 11 tahap/urutan graf, Persetujuan Final, 12 alat kanonik, berkas asli pengguna tidak berubah; tanpa dependensi atau rahasia baru.
- Kesenjangan jujur: uji visual manual peramban dan smoke run end-to-end dengan API key nyata belum dilakukan; downgrade migrasi `0015` akan gagal bila sudah ada baris `deadline_at IS NULL` (dihapus manual sebelum downgrade).

---

## 22. PR B — Modal Hapus Proyek dan Stabilitas Panggilan Model AI (24 Des 2026)

**Status**: ✅ Selesai dikerjakan (24 Des 2026); menunggu tinjauan APIP/TEGUH dan merge.

**Kontrak**: `1.0.33` (dari `1.0.32`) di `docs/KONTRAK_API.md`. **Migrasi**: tidak ada.

### Ringkasan Keputusan

- Modal bersama `ConfirmDeleteDialog` menggantikan dialog dua langkah lama di Riwayat dan Beranda. Judul `Hapus proyek?`, copy konfirmasi permanen, tombol `Batal`/`Ya, Hapus`, fokus awal ke `Batal`, `pending` mengunci tombol/Esc/klik luar, dan `role="alertdialog"`.
- Riwayat redirect ke `/?dihapus=1` setelah hapus sukses; Beranda menampilkan `Proyek dihapus.` lalu membersihkan query. Mode demo menampilkan notice simulasi dan tidak menghapus data.
- Beranda memiliki tombol hapus per baris proyek; state hapus dan pemuatan daftar dipisah ke `useHomeDelete` dan `useHomeProjects`.
- Log kegagalan model AI memuat `caller` (`plan_work`, `build_proposals`, `extract_rules`, `health_check`), `code`, `attempts`, dan `duration_ms` percobaan terakhir tanpa isi prompt/respons, URL, atau kredensial.
- Ekstraksi aturan prosa dipecah per bagian maksimal 10.000 karakter pada batas paragraf/baris/spasi lalu digabung berurutan. Kegagalan sebagian menjadi peringatan; semua bagian gagal tetap `PARSE_FAILED`; jalur tabel tetap didahulukan tanpa memanggil model.
- `backend/migrations/env.py` memakai `disable_existing_loggers=False` agar Alembic tidak mematikan logger aplikasi saat uji/operasi.

### Verifikasi

- `make check` hijau: ruff check/format, backend `505 passed, 2 skipped`, ESLint, tsc, frontend `266 passed`, build Next.js sukses.
- Uji baru: render modal hapus dan tombol hapus baris proyek, batas/urutan chunk, ekstraksi beberapa bagian, kegagalan sebagian, semua gagal `PARSE_FAILED`, panduan bertabel tanpa model, log pemanggil/kode/percobaan/durasi, dan `last_attempt_ms` pada `UpstreamError`.
- Invarian: payload API tidak berubah, 11 tahap/urutan graf, Persetujuan Final, 12 alat kanonik, berkas asli pengguna tidak berubah; tanpa dependensi atau rahasia baru.
- Kesenjangan jujur: interaksi fokus/Esc/klik luar diverifikasi manual (bukan uji DOM otomatis); smoke peramban dan panggilan model nyata belum dijalankan di sesi ini.

---

## 23. Perbaikan A/B/C — Pipeline Selesai Otomatis Tanpa Jeda Persetujuan (25 Des 2026)

**Status**: ✅ Selesai dikerjakan (25 Des 2026); menunggu tinjauan APIP/TEGUH dan merge. Perbaikan E (hapus `LLM_TIMEOUT_SECONDS`), F (frontend `summarizePlan`), dan dokumentasi H belum dikerjakan pada sesi ini.

**Keputusan**:
- Worker `_finish_examination` tidak lagi mengubah run ke `awaiting_approval`, tidak mencatat event `gate`, dan memanggil graf sampai `END`. Bila graf gagal sebelum status terminal, galat diteruskan agar `process_run` mencatat `failed`.
- `_close_completed_plan` menutup langkah `pending`/`running` menjadi `done` hanya untuk run `completed`, mempertahankan `skipped`, dan idempoten.
- Node `final_approval` memanggil `auto_resolve_final_approval`: temuan `open` menjadi `accepted` dengan `Approval` `accept`, temuan lama tidak konsisten dilengkapi sesuai statusnya (`EDIT` tanpa payload dinormalkan `accept`, `REJECTED` dipertahankan `reject`), tanpa temuan mencatat audit `final_approval_skipped_no_findings`.
- Semua keputusan otomatis memakai pemilik proyek sebagai actor, catatan `Diputuskan otomatis oleh sistem.`, audit `final_approval.decided` ber-`metadata.auto=true`, serta event `tool_result final_approval` netral. Fungsi idempoten dan tidak menduplikasi `Approval`.
- `triage_run` tidak mengubah status run, tidak memanggil `_finalize_plan`, dan hanya memancarkan status `running` `"Pemeriksaan selesai; menyusun usulan perbaikan."`. `route_after_load` bergantung pada `approvals_complete` saja.
- `write_revision` melewati usulan dengan aksi tak dikenal sebagai peringatan, bukan `POLICY_VIOLATION`.

**Verifikasi**:
- `make check` hijau: ruff check/format, backend `565 passed, 2 skipped`, ESLint, tsc, frontend `267 passed`, build Next.js sukses.
- Uji baru/lanjut: keputusan otomatis + paket terkirim, tanpa temuan → audit skip → paket terkirim, penutupan rencana generik dan idempoten, run gagal tidak ditutup, galat graf nonterminal menjadi `failed`, dan penyesuaian whole-flow yang tidak lagi berhenti di `awaiting_approval`.
- Invarian: berkas asli pengguna tidak diubah, tidak ada tangkapan isi proposal di log, tanpa perubahan skema/dependensi/endpoint, dan 12 alat kanonik tetap.

---

## 24. Perbaikan E/F/H — Penghapusan `LLM_TIMEOUT_SECONDS`, Progres Non-Skipped, dan Dokumen (25 Des 2026)

**Status**: ✅ Selesai dikerjakan (25 Des 2026); menunggu tinjauan APIP/TEGUH dan merge pada PR #86.

**Keputusan**:
- `DEFAULT_LLM_TIMEOUT_SECONDS`, field `Settings.llm_timeout_seconds`, pembacaan env `LLM_TIMEOUT_SECONDS`, parameter `timeout`/`self._timeout` di `ReasoningProvider`, penerusan dari `build_reasoning_provider`, dan variabel di `backend/.env.example` dihapus. `backend/.env` lokal yang masih memuat kunci lama aman diabaikan loader.
- Panggilan model biasa memakai `httpx.Timeout(None, connect=5.0, read=None, write=None, pool=None)`: tanpa batas baca, koneksi 5 detik, gagal cepat, retry maksimal 2 percobaan. Health-check startup memakai batas 5 detik tanpa retry.
- `summarizePlan` menghitung `total` sebagai jumlah langkah non-`skipped`; `done` tetap jumlah `done`, persentase aman `0` saat `total` nol.
- `docs/KONTRAK_API.md` naik ke `1.0.35` dan mencatat otomatisasi Persetujuan Final, agen yang membuat baris `approvals`, alur baru tanpa `interrupt`/event `gate`/`awaiting_approval`, kompatibilitas endpoint manual dan enum untuk run warisan, penghapusan `LLM_TIMEOUT_SECONDS`, serta progres non-`skipped`. `README.md`, `AGENTS.md`, `Revisi_PLAN.md`, dan `docs/AI_USAGE.md` diselaraskan.
- Tidak ada perubahan skema, migrasi, dependensi, maupun endpoint API.

**Verifikasi**:
- `make check` hijau: ruff check/format, backend `566 passed, 2 skipped`, ESLint, tsc, frontend `270 passed`, build Next.js sukses.
- Uji baru: `load_settings` tanpa `llm_timeout_seconds` dan env lama tidak error; panggilan model `connect == 5.0` dan `read is None`; health-check tetap ≤5 detik tanpa retry; `summarizePlan` 9 `done` + 1 `running` + 2 `skipped` = 90, 10 `done` + 2 `skipped` = 100, semua `skipped`/kosong aman tanpa `NaN`.
- Invarian: berkas asli pengguna tidak diubah, tidak ada isi proposal di log, tidak ada sisa `LLM_TIMEOUT_SECONDS` pada kode aktif/dokumen kecuali catatan penghapusan, dan alur baru tidak memakai `interrupt` atau event `gate`.

---

## 25. Integritas Persetujuan Final Otomatis dan Halaman Persetujuan Jujur (26 Des 2026)

**Status**: ✅ Selesai dikerjakan (26 Des 2026); menunggu tinjauan APIP/TEGUH dan merge pada PR #89.

**Kontrak**: `1.0.36` (dari `1.0.35`) di `docs/KONTRAK_API.md`. **Migrasi**: tidak ada. **Endpoint baru**: tidak ada. **Dependensi baru**: tidak ada.

### Keputusan

- **Opsi A dipertahankan**: Persetujuan Final otomatis atas nama pemilik; run baru tidak memakai `interrupt`, event `gate`, atau status `awaiting_approval`. Run tanpa temuan tetap mencatat audit `final_approval_skipped_no_findings` lalu mengirim paket.
- **P1 rencana dan status**: `close_completed_plan` menjadi helper bersama yang idempoten dan hanya menutup langkah `pending`/`running` untuk run `completed`; graf dan worker memakainya setelah paket sukses. Setiap perubahan rencana memancarkan event `plan`. Transisi ke `completed` mencatat event `status` `completed`. Validator rencana menyisipkan `final_approval` sebelum `write_revision`/`send_package` tanpa duplikat; payload tidak valid tetap menghasilkan rencana kosong.
- **P2 backend aditif**: `GET /projects` dan `GET /projects/{id}` menambah `updated_at` dan `awaiting_approval` (true hanya bila run terbaru berstatus `awaiting_approval`). Replay idempotensi `POST /runs/{id}/final-approval` mengembalikan respons tersimpan dengan `replayed: true`; respons pertama tidak memuat medan itu.
- **P2 frontend Persetujuan**: state `awaiting_approval` warisan menampilkan tombol `Setujui Semua` dengan dialog konfirmasi yang mengirim keputusan `accept` lewat endpoint lama ber-`Idempotency-Key`; state `completed` dan `failed` baca-saja, memuat temuan selesai lewat `GET /runs/{id}/findings`, dan mengenali keputusan otomatis dari audit `final_approval.decided` (`metadata.auto: true`) atau `final_approval_skipped_no_findings`. Replay menampilkan pesan "Keputusan sudah tersimpan sebelumnya." tanpa menulis ulang data.
- **P2 navigasi dan copy**: pemilih proyek nyata di layar Persetujuan; `/persetujuan` tanpa proyek menampilkan daftar proyek dan penanda menunggu; `/ruang-kerja` dan `/riwayat` tanpa proyek membuka proyek terbaru berdasarkan `updated_at` atau empty state layar; badge sidebar menghitung proyek `awaiting_approval` nyata (mode demo tetap); copy Kendali Peneliti membedakan run otomatis dan run warisan.

### Verifikasi

- `make check` hijau: ruff check/format, backend `571 passed, 2 skipped`, ESLint, tsc, frontend `280 passed`, build Next.js sukses.
- Uji baru: penutupan rencana idempoten dan hanya run `completed`, event `status`/`plan`, validator `final_approval` tanpa duplikat, replay `replayed: true`, field proyek `updated_at`/`awaiting_approval`, aksi bulk khusus run warisan, state selesai otomatis, deteksi audit otomatis, pemilih proyek/tautan/badge, dan copy Kendali Peneliti.
- Invarian: 11 tahap graf dan 12 alat kanonik tetap; berkas asli pengguna tidak ditimpa; tidak ada isi proposal di log; tanpa endpoint, migrasi, skema, atau dependensi baru.
- Kesenjangan jujur: uji asap manual peramban untuk tiga state Persetujuan dan pemilih proyek belum dijalankan pada sesi ini.

---

## 26. Audit Web Frontend: Bukti Temuan, Hapus Akun, Header Keamanan, dan Aksesibilitas (25 Des 2026)

**Status**: Selesai dikerjakan (25 Des 2026); diintegrasikan ke `main` melalui PR #90 (26 Des 2026), menunggu tinjauan TEGUH/APIP dan merge.

**Kontrak**: tidak berubah (`1.0.35`). **Backend/migrasi**: tidak ada perubahan.

### Ringkasan Keputusan

- Persetujuan Final menampilkan bukti dan tingkat keyakinan temuan. `ApprovalFindingView` memuat `confidence` dan `evidence`; `approvalEvidenceView`/`evidencePagesLabel` memformatnya untuk tampilan. Rincian dimuat gagal-lunak dari `GET /runs/{id}/findings` lewat `loadRunFindingDetails` (batas 100, paginasi sampai `total`) dan digabung berdasarkan id; bila rincian tidak termuat, UI menyatakan bukti/keyakinan belum tersedia tanpa menghentikan alur persetujuan. Kartu juga menampilkan label severity (`Wajib diperbaiki`/`Saran perbaikan`) dan memetakan `draft_locator` menjadi bagian/paragraf saat `draft_page` null, sehingga temuan DOCX tidak dilabeli "seluruh draf".
- Nama skema demo disatukan di `demoSchemes.ts`: `PDP-2026` → Penelitian Dosen Pemula (2026), `PT-2026` → Penelitian Terapan (2026), `PPS-2026` → Pengabdian kepada Masyarakat (2026), `PD-2026` → Pendidikan (2026). Beranda, Buat Proyek, Pelacakan, dan Riwayat memakai sumber yang sama. Teks temuan demo Ruang Kerja dan data Persetujuan memakai nama kanonik yang sama; id proyek demo PPS/PD diselaraskan dengan kode skemanya, dan fixture uji tidak lagi memakai label lama.
- Hapus akun di form masuk memakai `removeAccount.ts` dan `useAccountRemoval.ts`. Untuk akun yang sedang menjadi sesi aktif, identitas diverifikasi lewat `GET /auth/me`, lalu `DELETE /auth/me` dipanggil lebih dulu. Token dan entri lokal hanya dibersihkan setelah server sukses; bila verifikasi atau penghapusan gagal, sesi dan entri lokal dipertahankan serta galat ditampilkan. Sesi yang sudah berakhir (401) atau akun bukan sesi aktif cukup dihapus dari daftar lokal. Dialog `RemoveAccountDialog` memakai `role="alertdialog"`, `aria-modal`, `aria-labelledby`/`aria-describedby`, fokus awal ke Batal, Esc/klik luar menutup, dan tombol dinonaktifkan saat proses berjalan.
- Header keamanan disusun murni di `src/lib/security/headers.ts` dan dipasang untuk semua path di `next.config.ts`. CSP mengizinkan origin API (`NEXT_PUBLIC_API_URL`) dan `https://api.qrserver.com` untuk QR, melarang objek/frame, serta hanya menambahkan `unsafe-eval` dan WebSocket pada pengembangan; `upgrade-insecure-requests`, HSTS, dan `poweredByHeader: false` aktif pada produksi. Implementasi tidak mengklaim token HttpOnly: token tetap di penyimpanan peramban yang ada dan migrasi ke cookie HttpOnly dicatat sebagai kebutuhan backend.
- Aksesibilitas layar auth: `AuthLayout` memakai landmark `main`, nama aksesibel brand cocok dengan teks terlihat, tautan auth dan pemicu `PrivacyDialog` memiliki tinggi target sentuh minimal 24px, dan tombol tampilkan kata sandi berukuran 24px. Pemeriksaan 390px tidak menemukan overflow horizontal.
- Tombol retry kirim paket sengaja tidak ditambahkan di frontend: backend belum menyediakan route `POST /runs/{id}/send` meskipun kontrak mencantumkannya, sehingga diperlukan implementasi backend terlebih dahulu.

### Verifikasi

- `npm run lint`, `npx tsc --noEmit`, `npm test` (296 lulus), dan `npm run build` hijau.
- Server produksi lokal: `GET /login` 200, tanpa `X-Powered-By`, CSP memuat origin API + QR + `frame-ancestors 'none'` + `upgrade-insecure-requests`, HSTS aktif.
- Chromium headless/CDP 390×844: `/login`, `/daftar`, `/lupa-sandi`, `/reset-sandi` memiliki `scrollWidth=390`, `main` tersedia, tidak ada target sentuh terlihat di bawah 24px; dialog hapus akun terbuka dengan label/deskripsi ARIA, fokus awal Batal, Esc menutup, dan konfirmasi akun tanpa sesi menghapus entri lokal serta menampilkan notice.
- Uji baru: `removeAccount.test.ts` (7), `headers.test.ts` (4), `evidence.test.ts` (5), `findingDetails.test.ts`, `demoSchemes.test.ts` (4, termasuk teks Ruang Kerja dan Persetujuan), `FindingComparisonCard.test.tsx` (3), perluasan `live.test.ts`, dan uji severity di `model.test.ts`.
- Invarian: tidak ada perubahan backend, kontrak API, dependensi, atau rahasia; gerbang Persetujuan Final tidak dilewati/diubah dan tidak ada penulisan permanen/kirim sebelum persetujuan; berkas asli pengguna tetap tidak ditimpa.
- Kesenjangan jujur: verifikasi 390px/aksesibilitas baru dilakukan di Chromium headless dan server produksi lokal, belum di perangkat/jaringan nyata; penghapusan akun berantai/relasi FK dan migrasi cookie HttpOnly tetap pekerjaan backend; retry kirim paket menunggu endpoint backend.

---

## 27. Pagination Daftar 10 Entri per Halaman (26 Des 2026)

**Status**: Selesai dikerjakan (26 Des 2026); PR #91 (`feat/pagination-daftar`) terbuka dengan base `main` setelah PR #90 masuk, menunggu tinjauan TEGUH/APIP serta merge.

**Kontrak**: tidak berubah (`1.0.36`). **Backend/migrasi**: tidak ada perubahan.

### Ringkasan Keputusan

- Logika murni di `frontend/src/lib/pagination.ts` (`PAGE_SIZE = 10`, `pageCountFor`, `clampPage`, `paginate`, `syncPaginationState`) dan hook `usePagination` di `frontend/src/lib/usePagination.ts`. Nomor halaman dijepit saat data menyusut; reset ke halaman 1 saat kunci filter/daftar berubah.
- Komponen bersama `frontend/src/components/common/Pagination.tsx` memakai `role="navigation"`, info `Menampilkan 1–10 dari N`, tombol Sebelumnya/Berikutnya berstate disabled di ujung, nomor halaman aktif dengan `aria-current="page"`, dan label aksesibel per daftar. Komponen tidak dirender bila hanya satu halaman.
- Pagination diterapkan pada temuan Persetujuan Final, temuan dan rujukan Ruang Kerja, tabel proyek Beranda, linimasa versi, jejak audit, serta pemantauan pustaka (tabel dan kartu bersama halaman yang sama). Potongan lima rujukan Ruang Kerja dan footer sisa entrinya dihapus. `FindingGroupSection` dipisah agar `FindingList` tetap di bawah 120 baris.
- Filter status/kata kunci Beranda memakai kunci `${filter}|${query}` sehingga perubahan filter mereset halaman ke 1.
- Keputusan backend: pagination cukup sisi klien; daftar tetap memuat maksimum 100 entri per halaman. Parameter `limit`/`offset` aditif untuk `GET /runs/{id}/approvals` dicatat sebagai tindak lanjut di `docs/KONTRAK_API.md`, belum dikerjakan.

### Verifikasi

- `make check` hijau: ruff check/format, backend `571 passed, 2 skipped`, ESLint, tsc, frontend `317 passed`, build Next.js sukses.
- Uji baru: `frontend/src/lib/pagination.test.ts` (6 kasus: halaman pertama, halaman terakhir, data kosong, total kelipatan 10, clamp nomor halaman, reset halaman saat filter berubah) dan `frontend/src/components/common/Pagination.test.tsx` (3 kasus render: rentang/halaman aktif/tombol disabled, halaman terakhir, satu halaman tidak dirender).
- Invarian: tidak ada perubahan backend, kontrak API, dependensi, atau rahasia; 11 tahap graf, 12 alat kanonik, dan gerbang Persetujuan Final tidak disentuh; berkas asli pengguna tetap tidak ditimpa.
- Kesenjangan jujur: pagination belum diuji di peramban nyata/390px pada sesi ini; jalur server-side untuk data di atas 100 entri masih tindak lanjut.

---

## 28. Peluncur Otomatis Windows dan Stabilitas Lokal (28 Des 2026)

**Status**: Selesai dikerjakan (28 Des 2026); PR #97 (`feat/jalankan-windows`) terbuka dengan base `main`, menunggu tinjauan APIP/TEGUH serta merge.

**Kontrak**: tidak berubah (`1.0.36`). **Backend/migrasi**: tidak ada migrasi baru. **Dependensi baru**: tidak ada.

### Ringkasan Keputusan

- `start-windows.cmd` menjadi titik masuk Windows yang membungkus `scripts/windows/start.ps1` (PowerShell 5.1, ASCII) dengan perintah `run` (bawaan), `setup`, `doctor`, `test`, `seed`, serta opsi `-NoBrowser`, `-Reload`, `-BackendOnly`, `-FrontendOnly`, `-Force`.
- Prasyarat yang belum ada dipasang portabel tanpa hak admin: `uv` dan Node.js LTS ke `%LOCALAPPDATA%\Telisik\tools`, Python 3.12 melalui `uv python install` ke `%LOCALAPPDATA%\Telisik\python`; `backend/.venv` dibuat ulang bila hilang atau bukan Python 3.12; `frontend/node_modules` dipasang ulang dengan `npm.cmd ci` bila paket SWC Windows atau penanda lock hilang/berubah, selalu dengan `NODE_ENV=development` dan tanpa `npm.ps1`.
- `.env` dibuat dari `.env.example` tanpa menimpa nilai pengguna. `DEMO_PASSWORD` (16 karakter acak) dan `JWT_SECRET` (64 heksadesimal) diisi otomatis bila kosong/placeholder; rahasia tidak pernah dicetak ke layar atau log. Pengguna membaca kata sandi demo dari `backend/.env`.
- Bawaan memakai SQLite lokal `backend/.local/telisik.db` dan seed demo. Bila `DATABASE_URL` mengarah ke PostgreSQL/Supabase, migrasi dan seed otomatis dilewati; seed manual ke PostgreSQL membutuhkan `-Force`. `-Reload` dinonaktifkan otomatis untuk PostgreSQL.
- `scripts/windows/run_backend.py` memakai `WindowsSelectorEventLoopPolicy` sebelum uvicorn dijalankan (kompatibel dengan psycopg), sedangkan frontend dijalankan lewat `npm.cmd run dev -- -H 127.0.0.1 -p 3000`. Log ditulis ke `.local/logs/`, kedua proses dihentikan beserta pohon prosesnya saat keluar/Ctrl+C, dan port 8000/3000 diperiksa lebih dulu.
- Path SQLite relatif kini dipaku ke folder `backend/` lewat `resolve_database_url`, direktori induk dibuat oleh `ensure_database_directory` sebelum koneksi/migrasi, dan SQLite memakai `busy_timeout=5000` serta WAL untuk berkas. Ini membuat seed, Alembic, dan uvicorn konsisten dari direktori kerja mana pun.
- `scripts/seed_demo_run.py` melengkapi konstanta `DEMO_DRAFT_VERSION = "v1"` yang hilang sehingga seed demo berjalan di database baru; uji asap `test_seed_demo_run.py` menjalankan skrip pada SQLite sementara.
- Fixture `no_network` memakai helper bersama `block_external_network`: koneksi ke luar tetap diblokir, tetapi loopback (`127.0.0.1`, `::1`, `localhost`) diizinkan agar event loop Windows tidak gagal saat setup uji. Uji stream event juga menunggu frame yang dicari alih-alih menganggap frame pertama pasti event baru.

### Verifikasi

- Backend `577 passed, 2 skipped`; ruff check/format hijau. Frontend `317 passed`; ESLint, tsc, dan build Next.js hijau.
- `start-windows.cmd doctor` dan `setup` berhasil di repo utama; `run -NoBrowser` menghasilkan `/health` dengan `database: ok`, `/login` 200, dan login demo 200 bertoken.
- Uji salinan bersih dengan PATH minimal (tanpa uv/Node di PATH): skrip mengunduh uv dan Node.js LTS portabel, memastikan Python 3.12 tersedia (uv menemukan CPython 3.12.16 yang sudah dikelola uv di mesin uji), menjalankan `uv sync --frozen`, `npm ci`, membuat `.env` dan SQLite baru, menjalankan migrasi + seed demo, lalu `run -NoBrowser` kembali menghasilkan health, frontend 200, dan login demo 200; setelah dihentikan port 8000/3000 bebas.
- Uji baru: `test_config.py` (resolusi URL SQLite, default absolut, direktori induk) dan `test_seed_demo_run.py` (seed pada SQLite sementara).
- Invarian: tidak ada perubahan kontrak API, endpoint, skema/migrasi, dependensi, maupun rahasia di repo; berkas asli pengguna tidak disentuh; 12 alat kanonik dan gerbang Persetujuan Final tidak berubah.
- Kesenjangan jujur: bootstrap uv/Node diuji dengan PATH minimal tetapi tidak pada mesin Windows yang benar-benar kosong; unduhan Python 3.12 belum terpicu karena mesin uji sudah memiliki CPython 3.12 kelolaan uv; jalur PostgreSQL/Supabase dan `-Reload` belum diuji dengan server nyata; penghentian lewat Ctrl+C diverifikasi lewat penghentian pohon proses, bukan uji interaktif konsol.

---

## 29. Landing Publik Redesain 3 Viewport dan Rute `/beranda` (28–29 Des 2026)

**Status**: Selesai dikerjakan (28–29 Des 2026); PR #98 (`feat/landing-beranda`) terbuka dengan base `main`, menunggu tinjauan TEGUH/APIP serta merge. Landing Swiss editorial sebelumnya telah diganti dengan redesain dari berkas acuan `telisik_landing_page_redesign_3_viewport.html`; pada 29 Des 2026 `/` diubah agar selalu menampilkan landing untuk semua pengguna, termasuk yang sudah bersesi.

**Kontrak**: tidak berubah (`1.0.36`). **Backend/migrasi**: tidak ada perubahan. **Dependensi baru**: tidak ada.

### Ringkasan Keputusan

- `/` selalu menjadi landing page, baik untuk tamu maupun pengguna bersesi. Dasbor daftar proyek yang sebelumnya di `/` dipindahkan ke `/beranda` dan tetap terlindungi sesi. Middleware tidak lagi mengalihkan pengguna bersesi dari `/`; pengguna bersesi melihat tombol `Buka dasbor` ke `/beranda`, sedangkan tamu melihat CTA `Buat akun` dan tautan `Masuk`.
- Arah visual landing mengikuti redesain 3 viewport dan dibatasi pada scope `.landing-redesign`: permukaan putih `#FFFFFF`/`#F5F7FA`/`#E9EDF3`, garis hairline `#E2E6EC`, tinta `#0D1117`, aksen cobalt `#0F37B8`, font Plus Jakarta Sans untuk display dan Inter untuk teks, container maksimal 1200px, gutter 20/28/32px, header sticky 68/78px dengan drawer seluler, workbench simulasi pustaka bertab, pipeline lima baris, section cobalt empat langkah, batas klaim dua kolom, dan footer tiga kolom. Floating toolbar 3-viewport dari berkas HTML tidak dimasukkan ke produksi. Lima layar aplikasi tetap memakai token `DESIGN.md`; token landing baru dicatat sebagai addendum di `DESIGN.md`.
- Konten landing berada di `frontend/src/lib/landing/content.ts` dan `frontend/src/lib/landing/workbench.ts`, hanya menyebut fitur nyata: pemeriksaan format, kepatuhan panduan, lintas-cek sitasi dua arah, pemeriksaan angka, verifikasi pustaka ke Crossref/OpenAlex/DOAJ, revisi berkas baru, Persetujuan Final otomatis dengan audit `auto`, dan masa simpan 7 hari. Tidak ada testimoni atau statistik karangan; semua entri dan skor workbench diberi label simulasi/contoh entri.
- Tiga status referensi memakai komponen `StatusBadge` bersama dengan varian `landing`: `Terverifikasi` (hijau), `Perlu ditinjau` (kuning), `Bermasalah` (merah), disertai catatan bahwa tidak ditemukan bukan berarti palsu. Penafian dan batas klaim ditampilkan di landing.
- Komponen landing dipecah kecil (`LandingHeader`, `LandingHeaderActions`, `LandingMobileDrawer`, `LandingLogo`, `LandingHero`, `LandingCta`, `LandingAccountLinks`, `LandingWorkbench`, `LandingWorkbenchPanel`, `LandingChecks`, `LandingWorkflow`, `LandingBoundary`, `LandingFooter`, `LandingPage`), semuanya maksimal 120 baris dan tanpa `fetch` langsung. `LandingHeader` mengatur status gulir dan drawer seluler; `LandingWorkbench` mengatur tab status dengan peran ARIA dan navigasi tombol panah. Dialog `PrivacyDialog` dibuka dari section batas klaim dan footer.
- Status sesi di landing dibaca lewat `useHasValidSession` (`useSyncExternalStore`) dan label tautan diturunkan di `frontend/src/lib/landing/session.ts`; render server selalu dianggap tamu lalu hidrasi menyesuaikan sesi.
- `frontend/src/lib/auth/guards.ts` menambah `LANDING_PATH`, `APP_HOME_PATH`, dan `isPublicLanding`; `requiresAuth` mencakup `/beranda` dan rute proyek, `safeNextPath` memakai fallback `/beranda`, serta redirect setelah daftar/hapus dan tautan internal (logo, navigasi, Batal, Riwayat) diarahkan ke `/beranda`.
- `AppFrame` merender landing tanpa `AppShell` dan tanpa pemeriksaan sesi. Middleware mencocokkan `/` dan `/beranda/:path*`; tamu yang membuka `/beranda` diarahkan ke `/login?next=%2Fberanda`, sedangkan `/` diteruskan untuk tamu maupun pengguna bersesi.
- Teks empty state Beranda diselaraskan dengan perilaku terbaru: Persetujuan Final diputuskan otomatis oleh agen atas nama pemilik proyek dengan jejak audit `auto`.

### Verifikasi

- `npm.cmd run lint`, `npx.cmd tsc --noEmit`, `npm.cmd test` (334 lulus), dan `npm.cmd run build` hijau.
- Chromium headless/CDP pada 390x844, 768x1024, dan 1440x1000: `scrollWidth` sama dengan lebar viewport, tidak ada elemen overflow; tangkapan layar ketiga viewport diperiksa terhadap komposisi desain acuan.
- Interaksi Chromium: drawer seluler terbuka dengan empat tautan dan tertutup lewat Esc; tab workbench berpindah dari `Terverifikasi` ke `Perlu ditinjau` beserta panel yang terlihat; header sticky menampilkan garis bawah dan blur setelah digulir; dialog kebijakan privasi dari footer terbuka dengan judul benar, fokus awal ke tombol "Mengerti", Esc menutup, dan fokus kembali ke pemicu.
- Chromium dengan sesi valid untuk `/`: halaman tetap di `/` dan menampilkan landing; CTA hero, header, drawer seluler, dan footer berubah menjadi `Buka dasbor` ke `/beranda`; setelah sesi dihapus, CTA kembali `Buat akun` ke `/daftar`.
- Pemeriksaan rute HTTP lokal: `GET /` tamu 200; `GET /` dengan cookie sesi 200 tanpa redirect; `GET /beranda` tamu 307 ke `/login?next=%2Fberanda`; `GET /beranda` dengan cookie sesi 200; `GET /login?next=%2Fberanda` 200.
- Uji baru: `frontend/src/components/landing/LandingPage.test.tsx`, `LandingWorkbench.test.tsx` (tab, panel bawaan, tiga status, contoh entri), `StatusBadge.test.tsx` (varian landing dan token aplikasi tetap), `frontend/src/lib/landing/session.test.ts` (CTA tamu/bersesi), `frontend/src/middleware.test.ts` (landing tidak dialihkan untuk sesi valid dan dasbor tetap terlindungi), serta pembaruan `frontend/src/lib/auth/guards.test.ts`.
- Invarian: tidak ada perubahan backend, kontrak API, dependensi, atau rahasia; berkas asli pengguna tidak ditimpa; 12 alat kanonik dan Persetujuan Final otomatis tidak disentuh.
- Kesenjangan jujur: verifikasi visual dan rute baru dilakukan di Chromium headless dan server pengembangan lokal, belum di perangkat/jaringan nyata; pemeriksaan fokus keyboard diuji terbatas pada dialog privasi dan outline fokus, belum audit pembaca layar menyeluruh.

---

## 30. Logo Telisik Terbaru di Semua Permukaan (30 Des 2026)

**Status**: Selesai dikerjakan dan di-merge ke `main` (30 Des 2026) melalui PR #99 (`feat/ganti-logo-telisik-baru`); digabungkan atas instruksi pengguna setelah lint/tsc/uji/build hijau.

**Kontrak**: tidak berubah (`1.0.36`). **Backend/migrasi**: tidak ada perubahan. **Dependensi baru**: tidak ada.

### Ringkasan Keputusan

- Aset resmi `logo-telisik.svg` di root repositori (ikon folder/dokumen dengan lensa, latar `#002045`) menjadi satu-satunya bentuk logo di antarmuka. Sebelumnya aset ini belum dipakai di frontend.
- Komponen bersama `frontend/src/components/brand/TelisikLogo.tsx` merender geometri aset tersebut dengan `viewBox="0 0 512 512"`, `aria-hidden`, dan ID `clipPath` unik per instance melalui `useId` agar aman saat beberapa logo tampil di satu halaman.
- `Brand` mengganti ikon dokumen lama `24×24` dan pembungkus latar lama dengan `TelisikLogo` berukuran `size-8`, sehingga login, daftar, lupa/reset sandi, header/sidebar beranda, dan layar aplikasi lain ikut memakai logo baru.
- `LandingLogo` mendelegasikan ke `TelisikLogo` sehingga header dan footer landing memakai logo yang sama tanpa duplikasi SVG.
- Teks merek, tautan, ukuran tata letak, token warna, dan perilaku sesi tidak diubah.

### Verifikasi

- `npm.cmd run lint`, `npx.cmd tsc --noEmit`, `npm.cmd test` (336 lulus), dan `npm.cmd run build` hijau.
- Uji baru `frontend/src/components/brand/TelisikLogo.test.tsx` memastikan `Brand` dan `LandingLogo` merender path logo baru dan `Brand` tidak lagi memuat path ikon dokumen lama.
- Chromium headless/CDP 1440×1000 dan 390×844: logo baru terlihat di `/` (header dan footer), `/login`, dan `/daftar`, tanpa overflow horizontal; ukuran logo 40px di header landing, 24px di footer, dan 32px di halaman auth.
- Kesenjangan jujur: verifikasi peramban dilakukan di server produksi lokal dan Chromium headless; uji asap perangkat/jaringan nyata tetap tindak lanjut. Halaman beranda dengan sesi nyata tidak diuji ulang di peramban pada sesi ini karena backend tidak dijalankan, tetapi `Brand` yang sama sudah diverifikasi lewat uji render dan halaman auth.
- Invarian: tidak ada perubahan backend, kontrak API, dependensi, atau rahasia; berkas asli pengguna tidak ditimpa; 12 alat kanonik dan Persetujuan Final otomatis tidak disentuh.

---

## 31. Ruang Kerja Percakapan, Hapus Tautan Baca-Saja, dan Rename Peninjauan Hasil (31 Des 2026)

**Status**: Selesai dikerjakan dan didorong (31 Des 2026) lewat cabang `feat/rencana-lengkap-ui-persetujuan` dan PR #100; menunggu tinjauan APIP/TEGUH dan merge.

**Kontrak**: `1.0.38` (31 Des 2026). **Backend/migrasi**: `0016_chat_dan_hapus_tautan` menambah tabel `chat_messages` dan menghapus `share_links`. **Dependensi baru**: tidak ada.

### Ringkasan Keputusan

- Ruang Kerja memakai kolom utama percakapan agen dan panel artefak sekunder (tab Temuan/Daftar Pustaka, detail, ringkasan ukuran). Linimasa menggabungkan pesan tersimpan, langkah rencana, penalaran, panggilan alat, temuan, status, dan galat secara kronologis; `AgentStepStrip` dihapus. Logika linimasa murni berada di `frontend/src/lib/workspace/chat.ts`.
- Alur pra-run berhenti setelah unggahan dan persetujuan data, lalu pindah ke Ruang Kerja. Pengguna menyempurnakan tujuan lewat percakapan dan menekan **Mulai Pemeriksaan**; tombol yang sama dipakai untuk **Mulai Pemeriksaan Ulang** lewat `POST /projects/{id}/runs` bersama `services/run_start.py` (`begin_project_run`).
- Pemeriksaan ulang hanya untuk pemilik, tanpa run aktif, pada proyek `draft`/`needs_revision`/`submitted`. Versi draf terbaru (termasuk keluaran revisi) dipakai; run, revisi, artifact, laporan, dan surel lama tidak dihapus. `POST /projects` menerima `goal` opsional aditif.
- Percakapan disimpan di `chat_messages` dengan endpoint `GET/POST /projects/{id}/chat` (hanya pemilik). Keputusan balasan agen berupa JSON terstruktur `reply`/`goal`/`action` dengan validasi aksi dan fallback deterministik saat model tidak tersedia; pesan tidak ditulis ke log aplikasi.
- Tautan baca-saja dihapus total: rute, layanan, model, tipe, komponen, klien, konfigurasi laju, variabel lingkungan, izin CSP QR, dan dokumentasi aktif dibersihkan; migrasi `0016` menghapus `share_links`. Migrasi historis `0012` dan pemeriksaan riwayat tetap dipertahankan sebagai jejak.
- Label antarmuka **Persetujuan Final** diganti menjadi **Peninjauan Hasil**; pengenal teknis (`final_approval`, `/final-approval`, `/persetujuan`, aksi audit) dan alur otomatis dengan audit `auto` tidak diubah.
- Invarian: berkas asli tidak pernah ditimpa, tidak ada penulisan permanen atau pengiriman sebelum `final_approval_complete`, tidak ada isi proposal di log/audit, dan tidak ada rahasia di repo.

### Verifikasi

- `make check` hijau: backend `575 passed, 2 skipped`; ruff check/format hijau; frontend ESLint, tsc, `348 passed`, dan build Next.js sukses.
- Migrasi `0016` diuji naik dari basis data kosong, turun satu langkah, lalu naik lagi pada SQLite sementara; `test_migrations.py` memastikan `chat_messages` ada dan `share_links` tidak ada.
- Uji baru: backend `tests/test_chat.py` (7 uji: parsing keputusan, koreksi arah aksi, fallback deterministik, validasi pesan, simpan/baca pemilik, tolak pengguna lain, rerun lewat chat) dan `test_buat_proyek.py::test_pemeriksaan_ulang_memakai_draf_terbaru_dan_menjaga_run_lama`; frontend `frontend/src/lib/workspace/chat.test.ts` (4 uji linimasa dan kelayakan mulai ulang).
- Kesenjangan jujur: verifikasi interaktif obrolan di peramban nyata belum dijalankan pada sesi ini; uji frontend mencakup logika murni, tipe, build, dan komponen yang dirender uji yang ada.
- Invarian: tidak ada perubahan alur Peninjauan Hasil otomatis, berkas asli pengguna tidak ditimpa, 12 alat kanonik tetap, dan tidak ada rahasia baru.

---

## 32. Kartu Ruang Kerja Bertinggi Terbatas dan Tab Percakapan/Hasil (31 Des 2026)

**Status**: Selesai dikerjakan dan didorong (31 Des 2026) lewat cabang `feat/rencana-lengkap-ui-persetujuan` dan PR #101 (tindak lanjut setelah PR #100 di-merge ke `main`); menunggu tinjauan APIP/TEGUH dan merge.

**Kontrak**: tidak berubah (`1.0.38`). **Backend/migrasi**: tidak ada perubahan. **Dependensi baru**: tidak ada.

### Ringkasan Keputusan

- Ruang Kerja kini memakai satu kartu bersama `WorkspaceCard` dengan tinggi terbatas `clamp(480px, calc(100dvh - 260px), 760px)` dan `overflow-hidden`; linimasa percakapan menggulir di dalam kartu dan komposer tetap terlihat di bawah.
- Navigasi tingkat atas di kepala kartu berpindah antara **Percakapan** dan **Hasil** dengan peran ARIA `tablist`/`tab`/`tabpanel` serta tombol panah kiri/kanan. Bawaan tetap **Percakapan**; `?tampilan=percakapan|hasil` dapat memilih tampilan awal, sementara `?tab=temuan|pustaka` tetap menjadi sub-tab di dalam **Hasil**.
- Isi **Hasil** tidak berubah: sub-tab Temuan/Daftar Pustaka, daftar dan detail temuan/rujukan, panel gangguan sumber, serta ringkasan pengukuran. Panel ini memiliki gulir internal sendiri di dalam kartu.
- `StreamingWorkspaceBody` (idle/berjalan) dan `AuditWorkspaceBody` (audit/selesai) memakai kartu dan navigasi yang sama sehingga tata letak tidak melompat antar keadaan; `DemoAuditWorkspace` ikut memakai navigasi tersebut. Komponen `LiveStreamingWorkspace` dipisah agar semua komponen tetap ≤120 baris.
- Perilaku percakapan lama dipertahankan: **Mulai Pemeriksaan** eksplisit, pemeriksaan ulang, gulir otomatis, keadaan memuat/kosong, serta kendali berjalan/batal.

### Verifikasi

- `make check` hijau: backend `575 passed, 2 skipped`; ruff check/format hijau; frontend ESLint, tsc, `351 passed`, dan build Next.js sukses.
- Uji baru: `frontend/src/components/workspace/WorkspaceViewTabs.test.tsx` (2 uji render tab dan kartu) serta `frontend/src/lib/workspace/params.test.ts` diperluas untuk `tampilan` (5 kasus termasuk nilai tak dikenal dan array).
- Chromium headless 1440×1000 pada Ruang Kerja live: kartu setinggi `740px` berada dalam viewport (`bodyScroll` 1000), linimasa bergulir internal (`clientHeight` 504, `scrollHeight` 3182, `overflow-y: auto`), komposer terlihat di bawah kartu; tab **Hasil** menampilkan subtab Temuan/Daftar Pustaka, detail, dan ringkasan ukuran; `?tampilan=hasil` memilih tab **Hasil** sejak awal.
- Chromium headless 390×844: kartu selebar `342px`, tinggi `584px`, tanpa overflow horizontal; kedua tab tingkat atas dan subtab tetap dapat dijangkau.
- Kesenjangan jujur: verifikasi visual dilakukan pada data proyek live lokal dan Chromium headless; uji asap perangkat/jaringan nyata tetap tindak lanjut. Jalur demo tanpa sesi masih mengikuti perilaku penjaga rute yang sudah ada.
- Invarian: tidak ada perubahan backend, kontrak API, dependensi, atau rahasia; alur Peninjauan Hasil otomatis, berkas asli pengguna, 12 alat kanonik, dan tidak adanya isi proposal di log/audit tetap.
