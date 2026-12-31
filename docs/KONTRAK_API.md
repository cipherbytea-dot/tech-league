# KONTRAK_API.md — Telisik

Kontrak teknis antara backend, agen, dan frontend: skema basis data, kontrak antarmuka HTTP, parameter dan keluaran dua belas alat, state agen, serta semantik Peninjauan Hasil.

| Atribut | Nilai |
|---|---|
| Versi kontrak | 1.0.38 |
| Tanggal | 31 Desember 2026 |
| Subfase PLAN | 1.2–1.3, 2.1–2.5, 2.7–2.10, 3.1, 3.5–3.7, 4.1–4.5 (Fase 1–4) |
| Pemilik | APIP (backend/agen) + TEGUH (frontend), sesuai `PLAN.md` §2 |
| Status | ✅ Disetujui APIP dan TEGUH (1.0.0); 1.0.1–1.0.5 berisi perbaikan non-breaking. 1.0.6–1.0.12 menambah rincian pustaka aturan 2.3, pemeriksaan sitasi/angka 2.4–2.5, medan daftar proyek 2.7, rantai verifikasi referensi 3.1, medan pembuatan proyek 2.8, serta linimasa dan memori antarversi 4.4, pemantauan pascapengajuan 4.5, dan pelacak tenggat 3.5. 1.0.13–1.0.18 memperjelas pemantauan, Gerbang Persetujuan 3.6, eksekusi revisi 4.1, dan pengetatan Gerbang 2; 1.0.18 disetujui APIP/TEGUH pada 17 Des 2026. 1.0.19 menambah kontrak Riwayat 3.7 secara aditif; 1.0.20 menambah `proposal_type` tiga jenis proposal; 1.0.21 melengkapi rincian autentikasi & akun 2.10; 1.0.22 menetapkan sesi geser 60 menit dengan header `X-Refreshed-Token`; 1.0.23 menghapus peran peninjau dan Gerbang 2, mengganti Gerbang 1 dengan Peninjauan Hasil tunggal untuk peneliti, dan menetapkan masa berlaku tautan baca-saja 1–30 hari (default 7); 1.0.24 mencatat implementasi backend tautan baca-saja tanpa login (Tahap 2); 1.0.25 menambah event `thought` aditif untuk penalaran model; 1.0.26 menambah rencana kerja berbasis `goal` dengan medan aditif `PlanStep.reason` dan payload `plan` `planner`/`reason`; 1.0.27 menambah usulan pengganti aditif `references.replacement`, `replacement_proposals` pada Peninjauan Hasil, dan kode galat `REFERENCE_NOT_FOUND`; 1.0.28 menyambungkan ekstraksi aturan model di graf, memaksa aturan model `check_method=model`/`severity=catatan`, dan menambah payload `tool_result` `build_checklist` medan `extraction`/`reason`; 1.0.29 merapikan state agen dan menyelaraskan kontrak graf/checkpointer dengan kode (`finalize_audit` dihapus dari kontrak, `InMemorySaver` + tabel domain sebagai sumber kebenaran); 1.0.30 menambah `GET /meta/llm`, event degradasi `status` `kind=llm_degraded`, batas retry model 2 percobaan, dan pemisahan timeout koneksi; 1.0.31 menggabungkan Sprint A alur live (worker antrean, 6 alat kanonik, endpoint temuan, checkpointer PostgreSQL) dan seluruh Fase 3; 1.0.32 menjadikan tenggat, skema, dan gaya pustaka opsional pada `POST /projects`, mencocokkan ruleset berdasarkan jenis proposal + institusi bila skema kosong, dan menghapus tampilan tenggat/skema dari UI; 1.0.33 mencatat perubahan internal ekstraksi aturan bertahap dan log panggilan model tanpa mengubah payload; 1.0.34 melengkapi Sprint D tiga jenis proposal: aturan teks struktur/administratif 6.4, flag `citation_required` 6.5, batas angka per jenis 6.6, `proposal_type` di state graf 7.1, dan pengecualian temuan sitasi Pendidikan pada skor 9.1; 1.0.35 mengotomatiskan Peninjauan Hasil atas nama pemilik dengan audit `auto` dan menghapus `LLM_TIMEOUT_SECONDS` (panggilan model tanpa batas baca); 1.0.36 menambah medan proyek aditif `updated_at` dan `awaiting_approval` serta penanda `replayed: true` pada respons replay `POST /runs/{run_id}/final-approval`; 1.0.37 menetapkan rencana kerja kanonik 15 langkah yang selalu utuh dan penandaan status langkah oleh worker/graf; 1.0.38 menambah percakapan Ruang Kerja (`GET/POST /projects/{id}/chat`, tabel `chat_messages`, migrasi `0016_chat_dan_hapus_tautan`) dan menghapus total tautan baca-saja |
| Sumber aturan | `AGENTS.md`, `PLAN.md`, `PONDASI_PROYEK.md`, `DESIGN.md` |

**Sifat dokumen.** Dokumen ini normatif untuk penamaan, enum, bentuk payload, dan semantik. Detail implementasi internal (struktur kelas, ORM, antrean) tidak mengikat. Selama `docs/KONTRAK_API.md` belum berubah, frontend dan backend wajib mengikuti dokumen ini.

**Aturan perubahan.** Perubahan kontrak diusulkan lewat pull request, dicatat di §13, dan diberitahukan ke pemilik jalur lain pada hari yang sama (`AGENTS.md` §6, `PLAN.md` §5). Perubahan yang memutus kompatibilitas menaikkan versi mayor dan wajib disetujui kedua pemilik sebelum di-merge.

---

## 1. Konvensi Umum

### 1.1 Base URL dan versi

| Item | Nilai |
|---|---|
| Base path | `/api/v1` |
| Dev backend | `http://localhost:8000` |
| Frontend memanggil | `NEXT_PUBLIC_API_URL` + `/api/v1` |
| CORS | Origin frontend diizinkan lewat `CORS_ORIGINS`; header `Authorization` diizinkan; header respons `X-Request-ID` dan `X-Refreshed-Token` diekspos; cookie tidak dipakai |
| Format | JSON UTF-8, `Content-Type: application/json`, kecuali unggah/unduh berkas |
| Versi | Versi ada di path. Perubahan kompatibel tidak menaikkan versi path. |

Spesifikasi OpenAPI dihasilkan backend di `/api/v1/openapi.json` (dan `/docs` untuk Swagger UI pada mode non-produksi). Bila ada perbedaan antara OpenAPI hasil kode dan dokumen ini, dokumen ini yang berlaku sampai kontrak diperbarui. Autentikasi memakai header, bukan cookie, sehingga CORS tidak memerlukan `Allow-Credentials`.

### 1.2 Tipe data

| Tipe | Representasi |
|---|---|
| ID | UUID v4 sebagai string, contoh `3f1c2a9e-8b4d-4a61-9f2e-0c7d5b1a6e42` |
| Waktu | ISO 8601 UTC, contoh `2026-12-12T08:30:00Z`. Tampilan WIB dihitung frontend. |
| Tanggal tenggat | Masukan menerima ISO 8601 dengan offset (contoh `2026-12-31T23:59:00+07:00`); keluaran API selalu UTC `Z` |
| Durasi | Milidetik, bilangan bulat |
| Ukuran berkas | Byte, bilangan bulat |
| Nama medan JSON | `snake_case` |
| Nilai kosong | `null`, bukan string `""` |
| Boolean | `true` / `false`, bukan `1` / `0` |

### 1.3 Autentikasi dan peran

- Autentikasi memakai **Bearer JWT** (HS256). Header: `Authorization: Bearer <access_token>`.
- Klaim token: `sub` (user id), `role`, `iat`, `exp`, `jti`. Masa berlaku default 60 menit (`JWT_EXPIRES_MINUTES`) dan bersifat **geser**: setiap request terautentikasi yang tokennya masih sah menerbitkan token baru dengan masa berlaku 60 menit lagi lewat header respons `X-Refreshed-Token`. Setelah 60 menit tanpa aktivitas, token kedaluwarsa dan pengguna wajib masuk ulang. Kunci penandatangan `JWT_SECRET` hanya ada di `.env`.
- Logout bersifat klien: frontend membuang token. Daftar token yang dicabut tidak termasuk lingkup MVP.
- Peran akun hanya `peneliti`. Tidak ada akses tamu maupun tautan baca-saja; seluruh data proyek hanya dapat diakses pemilik yang bersesi.
- Registrasi publik selalu membuat akun `peneliti`. Tidak ada akun peninjau.
- Akun demo: `peneliti@telisik.example`. Kata sandi berasal dari `DEMO_PASSWORD` di `.env`, tidak pernah masuk repositori.
- Kata sandi minimal 8 karakter dan disimpan sebagai hash `hashlib.scrypt` (format `scrypt$N$r$p$garam$digest`, garam acak 16 byte).
- Token pemulihan sandi: 32 byte acak (base64url), hanya hash SHA-256 yang disimpan, berlaku 15 menit, dan sekali pakai.

### 1.4 Amplop galat

Semua respons galat memakai bentuk yang sama:

```json
{
  "error": {
    "code": "CONSENT_REQUIRED",
    "message": "Persetujuan pemrosesan data belum diberikan.",
    "details": { "project_id": "3f1c2a9e-8b4d-4a61-9f2e-0c7d5b1a6e42" },
    "request_id": "req_01J8Z6W3K4"
  }
}
```

- `message` aman ditampilkan ke pengguna, berbahasa Indonesia, tanpa isi proposal dan tanpa data pribadi.
- `details` opsional dan hanya berisi penanda teknis.
- `request_id` untuk korelasi log terstruktur.
- Daftar kode galat lengkap: §5.13.

### 1.5 Paginasi, filter, urutan

- Parameter: `limit` (default 20, maksimum 100) dan `offset` (default 0).
- Amplop daftar:

```json
{
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0
}
```

- Urutan default: `created_at` menurun, kecuali dinyatakan lain.
- Parameter filter yang tidak dikenal diabaikan; nilai filter yang tipenya salah menghasilkan `400 VALIDATION_ERROR`, bukan diam-diam.

### 1.6 Idempotensi

Aksi yang menimbulkan efek permanen atau eksternal wajib menerima header `Idempotency-Key` (string 8–128 karakter):

- `POST /runs/{run_id}/final-approval`
- `POST /projects/{project_id}/documents`
- `POST /runs/{run_id}/send` (pengiriman ulang setelah Peninjauan Hasil; lihat §5.9)

Kunci yang sama dengan isi permintaan yang sama mengembalikan respons pertama tanpa efek ganda. Pada `POST /runs/{run_id}/final-approval`, respons replay (1.0.36) memuat medan aditif `"replayed": true`; respons pertama tidak memuat medan itu. Kunci yang sama dengan isi berbeda menghasilkan `409 IDEMPOTENCY_CONFLICT`. Kunci disimpan minimal 24 jam.

Implementasi backend menyimpan kunci pada tabel internal `idempotency_keys` (`key` PK, `scope`, `request_hash`, `response_status`, `response_body`, `created_at`). Tabel ini bukan entitas produk dan tidak dihitung pada 17 tabel §4.3. Isi permintaan di-hash kanonik (JSON terurut); baris kedaluwarsa setelah 24 jam boleh dibersihkan kapan saja tanpa mengubah respons tersimpan yang masih berlaku.

### 1.7 Unggah dan unduh berkas

| Atribut | Nilai |
|---|---|
| Endpoint unggah | `multipart/form-data` |
| Ukuran maksimum | 10 MB (`MAX_UPLOAD_MB`, default 10) |
| Format panduan | `.pdf`, `.docx` |
| Format draf | `.docx`, `.pdf` |
| Format pengesahan | `.pdf` |
| Validasi | Ekstensi + tanda berkas (magic bytes), bukan hanya MIME dari klien |
| Penyimpanan | `storage_key`, contoh `projects/{project_id}/draft/{document_id}.docx` |
| Integritas | `sha256` dihitung server dan disimpan |
| Unduh | `GET /documents/{document_id}/file`, hanya pemilik proyek |
| Isolasi | Setiap proyek terikat satu `owner_id`; pengguna lain tidak boleh mengunduh. |

Berkas asli **tidak pernah ditimpa**. Versi baru selalu berkas baru dengan `document_id` baru.

### 1.8 Waktu dan zona

- Database dan API memakai UTC.
- Hitung mundur tenggat memakai **Asia/Jakarta (WIB, UTC+7)** di backend, lalu dikirim sebagai `days_remaining_wib` dan `deadline_label`.
- `days_remaining_wib = ceil((deadline_at - now_utc) / 1 hari)`, dihitung setelah mengonversi `deadline_at` ke WIB.
- Label contoh: `25 hari tersisa`, `Batas waktu: 14 hari lagi`, `Tenggat terlewat 3 hari`.
- **Usang sejak 1.0.32:** UI tidak menampilkan tenggat. Bila `deadline_at` bernilai `null`, `days_remaining_wib`, `deadline_label`, dan `deadline_state` bernilai `null`; medan tetap dikirim untuk kompatibilitas API.

### 1.9 Batas laju antarmuka

| Cakupan | Batas default |
|---|---|
| Per pengguna | 120 permintaan/menit |
| Login | 10 percobaan/menit per IP + surel |
| Unggah | 10 unggahan/jam per pengguna |
| Koneksi SSE | 1 koneksi aktif per run per pengguna |

Batas layanan luar (Crossref, OpenAlex, DOAJ) dikelola backend lewat antrean, cache, dan `mailto`, bukan oleh klien.

### 1.10 Privasi pada log

- Log terstruktur **tidak boleh** memuat isi proposal, kutipan, nama penulis, surel, atau token.
- Yang boleh dicatat: `request_id`, `project_id`, `run_id`, `tool_name`, `duration_ms`, `status`, `error_code`.
- `run_events` adalah data produk (panel pelacakan), bukan log sistem. Isinya penanda langkah dan angka, bukan teks proposal.
- Pesan galat yang dikembalikan ke klien tidak memuat isi berkas.

---

## 2. Peran dan Matriks Otorisasi

| Sumber daya / aksi | Peneliti (pemilik) |
|---|---|
| Lihat proyek | ✅ |
| Buat/ubah/hapus proyek | ✅ |
| Setujui pemrosesan data | ✅ |
| Unggah dokumen | ✅ |
| Unduh dokumen asli | ✅ |
| Mulai pemeriksaan | ✅ |
| Lihat temuan dan bukti | ✅ |
| Peninjauan Hasil (per temuan) | ✅ |
| Unduh revisi dan diff | ✅ |
| Percakapan Ruang Kerja | ✅ |
| Lihat jejak audit | ✅ |
| Hapus data proyek | ✅ |
| Batalkan run | ✅ |
| Verifikasi ulang referensi | ✅ |
| Jalankan pemantauan sekarang | ✅ |
| Akui peringatan pemantauan | ✅ |

- Semua akses proyek hanya untuk pemilik (`projects.owner_id = user.id`). Tidak ada peran peninjau, tidak ada penugasan peninjau, dan tidak ada tautan baca-saja publik.
- Pengguna lain mendapat `403 FORBIDDEN` atau `404 NOT_FOUND` sesuai kontrak; respons tidak membocorkan isi proyek.

---

## 3. Enum Kanonik

| Enum | Nilai | Catatan |
|---|---|---|
| `role` | `peneliti` | `tamu` bukan akun |
| `project_status` | `draft`, `checking`, `needs_revision`, `submitted`, `archived` | |
| `citation_style` | `apa`, `ieee`, `auto` | Gaya penulisan pustaka proyek; `auto` mendeteksi dari draf |
| `document_kind` | `guide`, `draft`, `endorsement` | `endorsement` = PDF pengesahan |
| `proposal_type` | `penelitian`, `pengabdian`, `pendidikan` | Jenis proposal akademik; default `penelitian` |
| `run_status` | `queued`, `running`, `awaiting_approval`, `completed`, `rejected`, `failed`, `cancelled` | `awaiting_approval` = menunggu Peninjauan Hasil untuk run warisan; alur baru tidak memasukinya. `rejected` dipertahankan untuk data lama |
| `run_event_type` | `plan`, `tool_call`, `tool_result`, `finding`, `gate`, `status`, `error`, `thought` | `thought` = penalaran model (aditif 1.0.25); `gate` dipertahankan untuk run warisan |
| `severity` | `penggugur`, `catatan` | Dua kelas temuan |
| `confidence` | `pasti`, `perkiraan`, `model` | Keyakinan bukti |
| `check_method` | `pasti`, `perkiraan`, `model` | Cara aturan diperiksa |
| `reference_status` | `verified`, `review`, `problem` | Hijau, kuning, merah |
| `verified_via` | `crossref`, `openalex`, `doaj` | |
| `finding_status` | `open`, `accepted`, `rejected`, `edited`, `fixed` | Transisi di §5.9 |
| `revision_status` | `draft`, `approved`, `rejected` | |
| `approval_gate` | `1` | hanya Peninjauan Hasil |
| `approval_decision` | `accept`, `reject`, `edit` | |
| `approval_target` | `finding`, `revision`, `package` | |
| `artifact_kind` | `revision_docx`, `report_pdf`, `package_zip` | |
| `ruleset_status` | `draft`, `active`, `archived` | |
| `extraction_strategy` | `library`, `cached`, `structured`, `model`, `manual_pending` | |
| `monitoring_alert_kind` | `retraction`, `metadata_changed`, `source_unavailable` | |

Aturan tampilan status referensi (dari `DESIGN.md`):

| Nilai | Label UI | Warna token |
|---|---|---|
| `verified` | Terverifikasi | `success` |
| `review` | Perlu Ditinjau | `warning` |
| `problem` | Ditarik penerbit | `error` |

Tidak ditemukan bukan berarti palsu. `review` tidak pernah ditampilkan sebagai "palsu" atau "plagiat".

---

## 4. Skema Basis Data

### 4.1 Prinsip

- PostgreSQL 15 (Supabase) sebagai target produksi; SQLAlchemy 2.0 + Alembic.
- Satu variabel `DATABASE_URL` menentukan koneksi. Kode tidak boleh bergantung pada fitur eksklusif Supabase.
- Tipe portabel untuk uji: `Uuid` (native di Postgres, CHAR(32) di SQLite), `JSON`/`JSONB` lewat varian, `Enum(native_enum=False)` menjadi VARCHAR + CHECK.
- Semua tabel memakai `created_at`/`updated_at` UTC.
- Penghapusan proyek memakai `ON DELETE CASCADE` pada tabel anak.
- Nama kolom `snake_case`; nama tabel jamak.

### 4.2 ERD

```mermaid
erDiagram
  users ||--o{ projects : owns
  users ||--o{ approvals : decides
  users ||--o{ audit_log : acts
  projects ||--o{ documents : contains
  projects ||--o{ runs : runs
  projects ||--o{ references : cites
  projects ||--o{ revisions : produces
  projects ||--o{ artifacts : produces
  projects ||--o{ audit_log : records
  projects ||--o{ chat_messages : records
  projects ||--o{ monitoring_jobs : schedules
  projects ||--o{ monitoring_alerts : raises
  rulesets ||--o{ rules : defines
  rulesets ||--o{ runs : applied_to
  documents ||--o{ rulesets : sources
  documents ||--o{ revisions : base
  documents ||--o{ revisions : output
  runs ||--o{ run_events : emits
  runs ||--o{ findings : finds
  runs ||--o{ approvals : gates
  runs ||--o{ revisions : produces
  references ||--o{ verification_attempts : attempts
  references ||--o{ monitoring_jobs : monitored_by
  references ||--o{ monitoring_alerts : alerts
  findings ||--o{ approvals : target
  revisions ||--o{ approvals : target
```

### 4.3 Tabel

#### `users`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `email` | varchar(320) | unik, disimpan huruf kecil |
| `password_hash` | varchar(255) | not null |
| `full_name` | varchar(120) | not null |
| `role` | enum `role` | not null |
| `institution` | varchar(160) | null |
| `is_demo` | boolean | default false |
| `created_at`, `updated_at` | timestamptz | not null |

#### `projects`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `owner_id` | uuid | FK `users.id`, not null |
| `title` | varchar(200) | not null |
| `scheme_code` | varchar(50) | not null, contoh `PDP-2026`; boleh string kosong sejak 1.0.32 |
| `scheme_name` | varchar(200) | not null; boleh string kosong sejak 1.0.32 |
| `institution` | varchar(160) | not null |
| `deadline_at` | timestamptz | null; opsional sejak migrasi `0015_proyek_tanpa_tenggat` |
| `citation_style` | enum `citation_style` | default `auto`; `apa`, `ieee`, `auto` |
| `status` | enum `project_status` | default `draft` |
| `goal` | text | null, maksimum 1000 karakter |
| `data_consent_at` | timestamptz | null |
| `retention_expires_at` | timestamptz | null |
| `created_at`, `updated_at` | timestamptz | not null |

Indeks: `(owner_id)`, `(status)`.

#### `documents`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `kind` | enum `document_kind` | not null |
| `version_label` | varchar(20) | null; draf wajib `v1`, `v2`, … |
| `original_filename` | varchar(255) | not null |
| `mime_type` | varchar(120) | not null |
| `size_bytes` | bigint | not null |
| `sha256` | char(64) | not null |
| `storage_key` | varchar(512) | not null |
| `page_count` | integer | null, diisi saat `read_document` |
| `parsed_json` | jsonb | null, struktur hasil baca |
| `note` | varchar(1000) | null; catatan unggahan, khususnya pengesahan |
| `uploaded_by` | uuid | FK `users.id` |
| `created_at` | timestamptz | not null |

Indeks: `(project_id, kind)`, `(project_id, created_at)`. Unik: `(project_id, kind, version_label)` bila `version_label` tidak null. Panduan boleh lebih dari satu versi; yang dipakai adalah `created_at` terbaru kecuali `guide_document_id` diberikan. Unik versi hanya berlaku untuk draf.

#### `rulesets`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `scheme_code` | varchar(50) | not null |
| `institution` | varchar(160) | not null |
| `proposal_type` | enum `proposal_type` | default `penelitian`; bagian kunci ruleset |
| `year` | integer | not null |
| `version` | integer | not null, default 1 |
| `name` | varchar(200) | not null |
| `deadline_at` | timestamptz | null; tenggat resmi skema; sejak 1.0.32 tidak dipakai `POST /projects` karena tenggat opsional |
| `source_document_id` | uuid | FK `documents.id`, null |
| `status` | enum `ruleset_status` | default `draft` |
| `extraction_strategy` | enum `extraction_strategy` | not null |
| `warnings` | jsonb | not null, default `[]`; peringatan baris ekstraksi yang dilewati |
| `created_at`, `updated_at` | timestamptz | not null |

Unik: `(scheme_code, institution, proposal_type, year, version)`. Unik parsial: satu baris `active` per `(scheme_code, institution, proposal_type, year)`. Pencocokan `scheme_code` dan `institution` persis (peka huruf besar-kecil); pengirim wajib memakai ejaan yang sama.

#### `rules`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `ruleset_id` | uuid | FK `rulesets.id`, cascade |
| `code` | varchar(64) | not null |
| `title` | varchar(200) | not null |
| `category` | varchar(40) | `format`, `struktur`, `sitasi`, `angka`, `administratif` |
| `requirement` | text | not null |
| `check_method` | enum `check_method` | not null |
| `severity` | enum `severity` | not null |
| `guide_page` | integer | null |
| `params` | jsonb | not null, default `{}` |
| `is_active` | boolean | default true |

Unik: `(ruleset_id, code)`.

#### `runs`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `ruleset_id` | uuid | FK `rulesets.id`, null |
| `goal` | text | not null, maksimum 1000 karakter |
| `status` | enum `run_status` | default `queued` |
| `plan` | jsonb | null |
| `penggugur_open` | integer | default 0 |
| `catatan_open` | integer | default 0 |
| `readiness_score` | integer | null sampai triase selesai |
| `error_code` | varchar(40) | null |
| `error_message` | varchar(300) | null, aman ditampilkan |
| `created_by` | uuid | FK `users.id` |
| `started_at`, `finished_at` | timestamptz | null |
| `created_at` | timestamptz | not null |

Indeks: `(project_id, created_at)`, `(status)`. Hanya satu run aktif per proyek (dijaga aplikasi + indeks parsial `status IN ('queued','running','awaiting_approval')`).

#### `run_events`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | bigserial | PK |
| `run_id` | uuid | FK `runs.id`, cascade |
| `seq` | integer | not null, urut per run |
| `type` | enum `run_event_type` | not null |
| `tool_name` | varchar(40) | null |
| `message` | varchar(300) | null, tanpa isi proposal |
| `payload` | jsonb | not null, default `{}` |
| `created_at` | timestamptz | not null |

Unik: `(run_id, seq)`. Indeks: `(run_id, seq)`.

#### `findings`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `run_id` | uuid | FK `runs.id`, cascade |
| `rule_id` | uuid | FK `rules.id`, null |
| `code` | varchar(64) | not null |
| `title` | varchar(200) | not null |
| `description` | text | not null |
| `severity` | enum `severity` | not null |
| `confidence` | enum `confidence` | not null |
| `evidence` | jsonb | not null; lihat §6.0 |
| `status` | enum `finding_status` | default `open` |
| `proposal` | jsonb | null, usulan perbaikan |
| `created_at`, `updated_at` | timestamptz | not null |

Indeks: `(run_id, severity, status)`, `(run_id, code)`.

#### `references`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `run_id` | uuid | FK `runs.id`, null; run verifikasi terakhir |
| `raw_text` | text | not null, entri pustaka apa adanya |
| `raw_hash` | varchar(64) | not null, sha256 teks ternormalisasi untuk dedupe |
| `doi` | varchar(255) | null, dinormalisasi |
| `title` | text | null |
| `authors` | text | null |
| `year` | integer | null |
| `journal` | varchar(300) | null |
| `status` | enum `reference_status` | not null |
| `verified_via` | enum `verified_via` | null |
| `metadata_match` | jsonb | null; skor per medan |
| `retraction_note` | text | null; teks publik dari penerbit |
| `replacement` | jsonb | null; usulan pengganti aditif dari `find_replacement` |
| `checked_at` | timestamptz | null |
| `created_at`, `updated_at` | timestamptz | not null |

Indeks: `(project_id, status)`, `(doi)`. Unik: `(project_id, doi)` bila DOI ada; bila tidak, `(project_id, raw_hash)`. `raw_hash` adalah sha256 teks ternormalisasi (huruf kecil, spasi dirapatkan). Verifikasi ulang memakai baris yang sama dan menambah `verification_attempts`. Baris referensi dibuat setelah verifikasi pertama selesai; selama proses, entri hidup di state agen. Dengan begitu `status` selalu salah satu dari tiga nilai kanonik.

#### `verification_attempts`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `reference_id` | uuid | FK `references.id`, cascade |
| `source` | enum `verified_via` | not null |
| `query` | text | not null |
| `found` | boolean | not null |
| `http_status` | integer | null |
| `latency_ms` | integer | null |
| `response_excerpt` | jsonb | null; medan ternormalisasi, bukan respons mentah penuh |
| `error_code` | varchar(40) | null |
| `created_at` | timestamptz | not null |

Indeks: `(reference_id, created_at)`.

#### `revisions`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `run_id` | uuid | FK `runs.id`, cascade |
| `base_document_id` | uuid | FK `documents.id` |
| `output_document_id` | uuid | FK `documents.id` |
| `status` | enum `revision_status` | default `draft` |
| `diff` | jsonb | not null, default `[]` |
| `approved_at` | timestamptz | null |
| `created_at` | timestamptz | not null |

#### `approvals`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `run_id` | uuid | FK `runs.id`, cascade |
| `gate` | smallint | `1` (Peninjauan Hasil) |
| `actor_id` | uuid | FK `users.id`, not null |
| `actor_role` | enum `role` | not null, disalin saat aksi |
| `target_type` | enum `approval_target` | not null |
| `target_id` | uuid | null |
| `decision` | enum `approval_decision` | not null |
| `note` | varchar(1000) | null |
| `edited_payload` | jsonb | null |
| `created_at` | timestamptz | not null |

Unik: `(run_id, gate, target_type, target_id)` untuk `target_id` tidak null.

#### `artifacts`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `run_id` | uuid | FK `runs.id`, null |
| `kind` | enum `artifact_kind` | not null |
| `storage_key` | varchar(512) | not null |
| `sha256` | char(64) | not null |
| `size_bytes` | bigint | not null |
| `created_at` | timestamptz | not null |

#### `audit_log`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | bigserial | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `run_id` | uuid | FK `runs.id`, null |
| `actor_id` | uuid | FK `users.id`, null (sistem) |
| `action` | varchar(60) | not null; daftar di §8.5 |
| `target_type` | varchar(30) | null |
| `target_id` | uuid | null |
| `metadata` | jsonb | not null, default `{}`; tanpa isi proposal |
| `created_at` | timestamptz | not null |

Indeks: `(project_id, created_at)`.

#### `monitoring_jobs`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `reference_id` | uuid | FK `references.id`, cascade |
| `next_run_at` | timestamptz | not null |
| `last_run_at` | timestamptz | null |
| `last_status` | enum `reference_status` | null |
| `is_active` | boolean | default true |
| `created_at` | timestamptz | not null |

Indeks: `(next_run_at)` parsial `is_active = true`.

#### `monitoring_alerts`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `reference_id` | uuid | FK `references.id`, cascade |
| `kind` | enum `monitoring_alert_kind` | not null |
| `message` | varchar(500) | not null |
| `acknowledged_at` | timestamptz | null |
| `created_at` | timestamptz | not null |

Indeks: `(project_id, acknowledged_at)`.

#### `chat_messages`

| Kolom | Tipe | Batasan |
|---|---|---|
| `id` | uuid | PK |
| `project_id` | uuid | FK `projects.id`, cascade |
| `role` | enum `chat_role` | `user` atau `assistant`, not null |
| `content` | text | not null |
| `created_at` | timestamptz | not null |

Indeks: `(project_id, created_at)`. Tabel dibuat oleh migrasi `0016_chat_dan_hapus_tautan`; migrasi yang sama menghapus tabel `share_links`. Isi percakapan tidak pernah ditulis ke log aplikasi.

### 4.4 Indeks tambahan dan kendala

- `users.email` unik (disimpan huruf kecil).
- `documents` unik `(project_id, kind, version_label)` bila label tidak null.
- `rulesets` parsial unik untuk versi aktif: `UNIQUE (scheme_code, institution, proposal_type, year) WHERE status = 'active'`; `force_refresh` mengarsipkan versi lama sebelum menyimpan versi aktif baru.
- `runs` parsial unik untuk status aktif per proyek: `UNIQUE (project_id) WHERE status IN ('queued','running','awaiting_approval')`.
- `findings` dan `approvals` memakai `ON DELETE CASCADE` agar jejak ikut terhapus saat proyek dihapus.
- `references.run_id` dan `rulesets.source_document_id` memakai `ON DELETE SET NULL`; `revisions.base_document_id`/`output_document_id` memakai `ON DELETE CASCADE` agar penghapusan proyek tidak terblokir.
- Semua `CHECK` enum dihasilkan dari `Enum(native_enum=False)`. Batas unik parsial (status run aktif, DOI, versi dokumen) ditulis eksplisit di migrasi PostgreSQL.

### 4.5 Retensi dan penghapusan

| Aturan | Nilai |
|---|---|
| Masa simpan default | 7 hari (`DATA_RETENTION_DAYS`) |
| Titik mulai | Setiap aktivitas memperbarui `retention_expires_at = now + 7 hari` pada persetujuan data, unggah, mulai run, dan keputusan Peninjauan Hasil |
| Pembersihan otomatis | Job harian 02.00 WIB |
| Yang dihapus saat kedaluwarsa | Baris proyek dan anak-anaknya termasuk percakapan, berkas di penyimpanan |
| Penghapusan manual | `DELETE /projects/{id}` segera menghapus berkas dan baris proyek; log aplikasi mencatat hash proyek tanpa isi |
| Audit | Ikut terhapus bersama proyek; selama hidup proyek mencatat siapa, apa, kapan, tanpa isi proposal |

Pembersihan wajib idempoten dan mencatat jumlah objek terhapus tanpa data pribadi.

### 4.6 Portabilitas untuk uji

- Uji unit deterministik tidak menyentuh basis data.
- Uji lapisan DB memakai SQLite in-memory dengan `PRAGMA foreign_keys=ON`, tipe portabel, dan `Base.metadata.create_all` (bukan Alembic).
- Migrasi Alembic diuji terhadap PostgreSQL (Supabase atau lokal). Migrasi tidak dihasilkan dari SQLite.
- Checkpointer LangGraph: PostgreSQL di produksi/dev Supabase, SQLite/InMemory untuk uji. `thread_id` = `run_id`.

---

## 5. Kontrak Antarmuka HTTP

### 5.1 Peta layar ke endpoint

| Layar (`referensi-ui/`) | Endpoint utama |
|---|---|
| Masuk / Daftar / Lupa sandi | §5.2 |
| Beranda (daftar proyek, tenggat) | `GET /projects`, `GET /projects/{id}/readiness` |
| Buat Proyek (unggah + persetujuan) | `POST /projects`, `POST /projects/{id}/consent`, `POST /projects/{id}/documents` |
| Ruang Kerja (percakapan, temuan, pustaka, pelacakan) | `GET/POST /projects/{id}/chat`, `POST /projects/{id}/runs`, `GET /runs/{id}`, `GET /runs/{id}/events`, `GET /runs/{id}/findings`, `GET /projects/{id}/references`, `GET /references/{id}/attempts` |
| Peninjauan Hasil | `GET /runs/{id}/approvals`, `POST /runs/{id}/final-approval`, `GET /revisions/{id}/diff` |
| Riwayat | `GET /projects/{id}/runs`, `GET /projects/{id}/revisions`, `GET /projects/{id}/artifacts`, `GET /artifacts/{id}/file`, `GET /projects/{id}/audit`, `GET /projects/{id}/monitoring` |

### 5.2 Autentikasi

#### `POST /auth/register`

Publik. Membuat akun `peneliti`.

```json
{ "email": "nama@kampus.ac.id", "password": "minimal8", "full_name": "Nama Lengkap", "institution": "Universitas Contoh" }
```

`full_name` wajib; `institution` opsional. `email` disimpan huruf kecil dan harus unik.

Respons `201`:

```json
{
  "user": { "id": "…", "email": "nama@kampus.ac.id", "full_name": "Nama Lengkap", "role": "peneliti", "institution": "Universitas Contoh" },
  "access_token": "…",
  "token_type": "bearer",
  "expires_in": 3600
}
```

Galat: `400 VALIDATION_ERROR`, `409 EMAIL_TAKEN`.

#### `POST /auth/login`

```json
{ "email": "peneliti@telisik.example", "password": "…" }
```

Respons `200` sama seperti registrasi. Galat: `401 INVALID_CREDENTIALS`, `429 RATE_LIMITED`.

#### `GET /auth/me`

Respons `200`: objek `user` beserta header `X-Refreshed-Token` berisi token baru masa berlaku geser 60 menit. Galat: `401 UNAUTHENTICATED` (tanpa header penyegaran).

#### `POST /auth/password-reset/request`

```json
{ "email": "…" }
```

Selalu `202` dengan `{"status":"accepted"}` untuk mencegah enumerasi akun. Bila surel ada, token pemulihan dikirim lewat layanan surel; token tidak pernah dikembalikan API. Token dibuat acak 32 byte, disimpan sebagai hash SHA-256 dengan masa berlaku 15 menit, dan ditandai terpakai saat konfirmasi berhasil. Tautan surel mengarah ke `/reset-sandi?token=…` di frontend; token tidak pernah masuk log.

#### `POST /auth/password-reset/confirm`

```json
{ "token": "…", "new_password": "…" }
```

Respons `204`. `new_password` minimal 8 karakter. Token yang tidak ditemukan, sudah dipakai, atau kedaluwarsa ditolak `400 INVALID_RESET_TOKEN`; setelah sandi diganti, seluruh token pemulihan aktif milik akun yang sama tidak berlaku lagi. Galat: `400 INVALID_RESET_TOKEN`, `400 VALIDATION_ERROR`.

### 5.3 Meta

#### `GET /health`

Tanpa autentikasi.

```json
{ "status": "ok", "version": "0.1.0", "database": "ok" }
```

#### `GET /meta/tools`

Untuk panel pelacakan agen. Tanpa autentikasi, cache 1 jam.

```json
{
  "items": [
    { "name": "read_document", "label": "Membaca dokumen", "category": "baca_berkas", "deterministic": true, "external": false },
    { "name": "measure_format", "label": "Mengukur format", "category": "baca_berkas", "deterministic": true, "external": false },
    { "name": "build_checklist", "label": "Menyusun daftar periksa", "category": "internal", "deterministic": false, "external": false },
    { "name": "check_compliance", "label": "Memeriksa kepatuhan", "category": "internal", "deterministic": true, "external": false },
    { "name": "crosscheck_citations", "label": "Lintas-cek sitasi", "category": "internal", "deterministic": true, "external": false },
    { "name": "check_numbers", "label": "Memeriksa konsistensi angka", "category": "internal", "deterministic": true, "external": false },
    { "name": "query_crossref", "label": "Menanyakan Crossref", "category": "api_eksternal", "deterministic": false, "external": true },
    { "name": "query_openalex", "label": "Menanyakan OpenAlex", "category": "api_eksternal", "deterministic": false, "external": true },
    { "name": "query_doaj", "label": "Menanyakan DOAJ", "category": "api_eksternal", "deterministic": false, "external": true },
    { "name": "find_replacement", "label": "Mencari pengganti terverifikasi", "category": "api_eksternal", "deterministic": false, "external": true },
    { "name": "write_revision", "label": "Menulis revisi", "category": "tulis_berkas", "deterministic": true, "external": false },
    { "name": "send_package", "label": "Mengirim paket", "category": "webhook", "deterministic": false, "external": true }
  ]
}
```

#### `GET /meta/llm`

Tanpa autentikasi, `Cache-Control: no-store`. Melaporkan hasil health-check model AI terakhir saat startup. Tidak pernah memuat prompt, isi respons, atau kunci API.

```json
{
  "llm": {
    "configured": true,
    "reachable": false,
    "last_error": "UPSTREAM_TIMEOUT",
    "checked_at": "2026-12-22T08:00:00Z"
  }
}
```

- Bila LLM tidak dikonfigurasi: `configured: false`, `reachable: null`, `last_error: null`, `checked_at: null`.
- `last_error` dapat berisi `UPSTREAM_TIMEOUT`, `UPSTREAM_UNAVAILABLE`, `UPSTREAM_RATE_LIMITED`, `UPSTREAM_REJECTED`, atau `INVALID_RESPONSE`.
- Health-check startup mengirim prompt minimal `ping` dengan timeout pendek (maksimum 5 detik) dan tanpa retry.

#### `GET /rulesets`

Memerlukan Bearer. Query: `scheme_code`, `institution`, `proposal_type`, `year` (semua opsional), `limit` (default 20, maksimum 100), `offset`. Urutan `year` menurun, lalu `scheme_code`, lalu `version` menurun. Hanya ruleset berstatus `active` yang dikembalikan; `draft` dan `archived` disembunyikan dari semua peran.

```json
{ "items": [ { "id": "…", "scheme_code": "PDP-2026", "name": "Penelitian Dosen Pemula 2026", "institution": "Kemendikbudristek",
  "proposal_type": "penelitian", "year": 2026, "version": 1, "rule_count": 24, "deadline_at": "2026-12-31T16:59:00Z", "deadline_label": "31 Des 2026, 23.59 WIB" } ], "total": 1, "limit": 20, "offset": 0 }
```

`name` adalah kolom `rulesets.name`. `rule_count` dihitung dari jumlah baris `rules` dengan `ruleset_id` tersebut (bukan kolom tersimpan).

Medan aditif 1.0.11:

| Medan | Tipe | Arti |
|---|---|---|
| `deadline_at` | string ISO-8601 atau `null` | Tenggat resmi skema dari `rulesets.deadline_at`, disimpan UTC; `null` bila tidak diketahui. |
| `deadline_label` | string atau `null` | `deadline_at` dalam WIB, contoh `31 Des 2026, 23.59 WIB`; `null` bila tidak ada. Dihitung dengan aturan §1.8. |

Sejak 1.0.32 form Buat Proyek tidak meminta skema, gaya pustaka, atau tenggat. `ruleset.id` tetap dikirim sebagai `ruleset_id`; `scheme_code`/`deadline_at` tidak wajib dikirim ke `POST /projects`.

### 5.4 Proyek

Objek proyek (dipakai di daftar, detail, dan respons tulis):

```json
{
  "id": "…",
  "title": "Proposal PDP 2026",
  "scheme_code": "PDP-2026",
  "scheme_name": "Penelitian Dosen Pemula 2026",
  "institution": "Kemendikbudristek",
  "proposal_type": "penelitian",
  "goal": "Periksa margin dan daftar pustaka proposal saya.",
  "status": "draft",
  "deadline_at": "2026-12-31T16:59:00Z",
  "deadline_label": "31 Des 2026, 23.59 WIB",
  "days_remaining_wib": 19,
  "deadline_state": "on_track",
  "penggugur_open": 0,
  "catatan_open": 0,
  "readiness_score": null,
  "latest_run_id": null,
  "data_consent_at": null,
  "retention_expires_at": null,
  "created_at": "2026-12-12T08:30:00Z",
  "updated_at": "2026-12-12T08:30:00Z",
  "awaiting_approval": false
}
```

`readiness_score` bernilai `null` sampai run pertama selesai triase. Sejak 1.0.32 `scheme_code`/`scheme_name` dapat string kosong, sedangkan `deadline_at`, `deadline_label`, `days_remaining_wib`, dan `deadline_state` bernilai `null` bila proyek tanpa tenggat.

Medan aditif 1.0.14: `deadline_state` (`on_track` > 7 hari, `close` 1–7 hari, `overdue` ≤ 0) disertakan pada objek proyek dan setiap baris `GET /projects`. Sejak 1.0.32 UI tidak lagi menampilkan tenggat; medan tenggat dipertahankan sebagai medan usang untuk kompatibilitas.

#### `GET /projects`

Hanya proyek milik peneliti (`owner_id`). Filter: `status`, `q` (judul atau nama skema), paginasi. Urutan: status yang perlu tindakan lebih dulu (`needs_revision`, `checking`, `draft`, `submitted`, `archived`), lalu tenggat terdekat dengan proyek tanpa tenggat (`deadline_at` null) di paling akhir, lalu `created_at` terbaru.

```json
{
  "items": [
    {
      "id": "…",
      "title": "Proposal PDP 2026",
      "scheme_code": "PDP-2026",
      "scheme_name": "Penelitian Dosen Pemula 2026",
      "institution": "Kemendikbudristek",
  "proposal_type": "penelitian",
      "status": "needs_revision",
      "deadline_at": "2026-12-31T16:59:00Z",
      "deadline_label": "31 Des 2026, 23.59 WIB",
      "days_remaining_wib": 19,
      "deadline_state": "on_track",
      "penggugur_open": 3,
      "catatan_open": 5,
      "readiness_score": 15,
      "latest_run_id": "…",
      "created_at": "2026-12-12T08:30:00Z",
      "updated_at": "2026-12-12T09:15:00Z",
      "awaiting_approval": false,
      "document_badge": { "version_label": "v2", "format": "docx", "estimated": false },
      "finding_summary": "Anggaran & lembar pengesahan",
      "reference_summary": {
        "status": "problem",
        "label": "1 Bermasalah",
        "detail": "12 cocok · 2 perlu dicek",
        "icon": "alert"
      },
      "retracted_count": 0
    }
  ],
  "total": 1, "limit": 20, "offset": 0
}
```

`readiness_score` bernilai `null` bila proyek belum pernah diperiksa. Ringkasan referensi belum menjadi bagian respons daftar sampai tabel `references` tersedia pada Fase 3.

Medan tambahan berikut bersifat opsional dan aditif. Frontend boleh mengabaikannya tanpa perubahan perilaku.

| Medan | Tipe | Arti |
|---|---|---|
| `updated_at` | timestamp ISO 8601 UTC | Waktu terakhir proyek diperbarui (aditif 1.0.36). Dipakai pemilih proyek untuk mengurutkan proyek terbaru. |
| `awaiting_approval` | boolean | `true` bila run terbaru proyek berstatus `awaiting_approval` (run warisan). Bernilai `false` bila belum ada run atau run baru sudah otomatis (aditif 1.0.36). |
| `document_badge` | object atau `null` | `{ "version_label": "v2", "format": "docx"\|"pdf", "estimated": boolean }`. `estimated` true bila format dibaca dari perkiraan PDF, bukan dari berkas DOCX. |
| `finding_summary` | string atau `null` | Topik temuan penggugur yang perlu diperbaiki, kalimat pendek tanpavonis. |
| `reference_summary` | object atau `null` | `{ "status": "verified"\|"review"\|"problem", "label": string, "detail": string, "icon": "alert"\|"retracted" }`. `status` memakai tiga status referensi kanonik. |
| `retracted_count` | integer | Jumlah artikel yang ditarik penerbit pada proyek. |

#### `POST /projects`

```json
{
  "title": "Proposal PDP 2026",
  "institution": "Kemendikbudristek",
  "proposal_type": "penelitian"
}
```

- `scheme_code` dan `scheme_name` opsional (sejak 1.0.32), default string kosong. Panjang maksimum tetap 50 dan 200 karakter bila diisi.
- Bila `scheme_code` kosong, pencocokan ruleset aktif memakai `proposal_type` + `institution` (tanpa filter skema). Bila skema diisi, ruleset harus cocok dengan skema tersebut. Bila tidak ada ruleset cocok, proyek tetap dibuat dan respons memuat `warnings: [{ "code": "RULESET_MISSING", "message": "Pustaka aturan belum tersedia; unggah panduan untuk membangunnya." }]`.
- `deadline_at` opsional (sejak 1.0.32), default `null`. Bila diisi, terima ISO 8601 dengan offset dan simpan UTC. Form UI tidak lagi mengirim tenggat.
- `citation_style` opsional (aditif 1.0.11). Nilai `apa`, `ieee`, atau `auto`; default `auto`. UI tidak lagi menanyakan gaya; `auto` dipakai `crosscheck_citations` untuk mendeteksi gaya dari draf dan dipakai `write_revision` pada run berikutnya.
- `proposal_type` opsional (aditif 1.0.20). Nilai `penelitian`, `pengabdian`, atau `pendidikan`; default `penelitian`. Menentukan ruleset yang dipakai dan alat yang dijalankan (sitasi hanya untuk penelitian & pengabdian).
- `goal` opsional (aditif 1.0.38, maksimum 1000 karakter). Tujuan pemeriksaan awal dari form Buat Proyek; dapat diperbarui lewat percakapan Ruang Kerja.
- Respons `201`: objek proyek + `warnings` (array, boleh kosong). Status awal `draft`.
- Galat: `400 VALIDATION_ERROR`, `403 FORBIDDEN` (bukan peneliti).

#### `GET /projects/{project_id}`

Respons `200`: objek proyek + `documents` ringkas.

#### `PATCH /projects/{project_id}`

Medan yang boleh diubah pemilik: `title`, `deadline_at`, `citation_style`. `deadline_at` boleh `null` untuk menghapus tenggat. `citation_style` (aditif 1.0.11) hanya memengaruhi run berikutnya dan boleh diubah selama status `draft` atau `checking` sebelum keputusan Peninjauan Hasil pertama. Tidak boleh setelah status `submitted`. Galat: `403 FORBIDDEN`, `409 PROJECT_LOCKED`.

#### `DELETE /projects/{project_id}`

Pemilik saja. Respons `204`. Menulis ringkasan penghapusan ke log aplikasi (hash proyek, tanpa isi), lalu menghapus berkas dan seluruh baris proyek, termasuk `audit_log` (lihat §4.5).

#### `POST /projects/{project_id}/consent`

Persetujuan eksplisit pemrosesan data.

```json
{ "accepted": true }
```

- `accepted` harus `true`. `false` menghasilkan `400 CONSENT_DECLINED`.
- Menyetel `data_consent_at` dan `retention_expires_at`.
- Respons `200`: `{ "data_consent_at": "…", "retention_expires_at": "…" }`.

#### `GET /projects/{project_id}/readiness`

```json
{
  "project_id": "…",
  "latest_run_id": "…",
  "penggugur_open": 3,
  "catatan_open": 5,
  "readiness_score": 15,
  "deadline_at": "2026-12-31T16:59:00Z",
  "deadline_label": "31 Des 2026, 23.59 WIB",
  "days_remaining_wib": 19,
  "deadline_state": "on_track",
  "status": "needs_revision"
}
```

`deadline_state`: `on_track` (> 7 hari), `close` (1–7 hari), `overdue` (≤ 0); bila proyek tanpa tenggat, `deadline_at`, `deadline_label`, `days_remaining_wib`, dan `deadline_state` bernilai `null`. Bila proyek belum pernah diperiksa, `latest_run_id` dan `readiness_score` bernilai `null`, hitungan bernilai `0`, dan status `draft`. Rumus skor: §9.1.

### 5.5 Dokumen

#### `POST /projects/{project_id}/documents`

`multipart/form-data`, memerlukan `Idempotency-Key` dan persetujuan data.

| Medan | Tipe | Wajib | Catatan |
|---|---|---|---|
| `file` | berkas | ya | Maksimum 10 MB |
| `kind` | string | ya | `guide`, `draft`, `endorsement` |
| `version_label` | string | kondisional | Wajib bila `kind=draft`; contoh `v1`. Untuk `guide`/`endorsement` boleh null. |
| `note` | string | tidak | Catatan unggahan; dipakai layar pengesahan. Maksimum 1000 karakter. |

Respons `201`:

```json
{
  "id": "…",
  "project_id": "…",
  "kind": "draft",
  "version_label": "v1",
  "original_filename": "proposal_v1.docx",
  "mime_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "size_bytes": 184320,
  "sha256": "…",
  "storage_key": "projects/…/draft/….docx",
  "created_at": "…"
}
```

Galat: `409 CONSENT_REQUIRED`, `413 FILE_TOO_LARGE`, `415 UNSUPPORTED_MEDIA_TYPE`, `422 FILE_UNREADABLE`, `409 DUPLICATE_DOCUMENT` (sha256 sama pada proyek dan jenis yang sama), `403 DATA_POLICY_RESTRICTED` (server berjalan dengan `LLM_DATA_POLICY=synthetic_only`: endpoint unggah ditutup, data sintetis hanya dimuat lewat `make seed`).

`422 FILE_UNREADABLE` hanya untuk tanda berkas/struktur dasar yang tidak valid. Kegagalan parsing penuh terjadi saat run dan menghasilkan `run.failed` dengan `error_code`, bukan unggahan yang ditolak.

#### `GET /projects/{project_id}/documents`

Daftar dokumen, urut `created_at` menurun. Filter `kind`.

```json
{ "items": [ { "id": "…", "kind": "draft", "version_label": "v2", "original_filename": "proposal_v2.docx", "size_bytes": 184320, "page_count": 25, "note": null, "created_at": "…" } ], "total": 1, "limit": 20, "offset": 0 }
```

#### `GET /documents/{document_id}/file`

Mengembalikan berkas biner dengan `Content-Disposition: attachment`. Hanya pemilik proyek. Galat: `403 FORBIDDEN`, `404 NOT_FOUND`, `410 GONE` (sudah dibersihkan retensi). Frontend wajib mengunduh lewat `fetch` dengan header `Authorization`, lalu menyimpan blob; tautan `<a href>` langsung tidak membawa token.

### 5.6 Pemeriksaan (run) dan pelacakan

#### `POST /projects/{project_id}/runs`

```json
{ "goal": "Periksa proposal saya terhadap panduan ini. Pastikan semua pustaka saya nyata dan masih valid. Saya mau kirim lusa.", "ruleset_id": null, "guide_document_id": null, "draft_document_id": null }
```

- Wajib ada dokumen `draft`. Dokumen `guide` wajib kecuali proyek sudah memiliki ruleset `active` yang cocok dengan `proposal_type`/`institution`/`year` proyek (ditambah `scheme_code` bila diisi); dalam hal itu `guide_document_id` boleh null dan agen memakai aturan tersimpan. Tahun proyek diambil dari `deadline_at` WIB, atau tahun WIB saat ini bila tenggat kosong.
- Bila `guide_document_id`/`draft_document_id` tidak dikirim, agen memakai panduan terbaru dan draf dengan nomor versi tertinggi (fallback `created_at` terbaru).
- `ruleset_id` opsional; bila null, agen memilih/membangun ruleset.
- Status proyek menjadi `checking`.
- Layar Buat Proyek 2.8 memakai satu tombol: validasi lokal → `POST /projects` → `POST /projects/{id}/consent` → unggah panduan (opsional) → unggah draf `v1`, lalu pindah ke Ruang Kerja tanpa langsung memulai run. Pengguna menyempurnakan instruksi lewat chat dan menekan **Mulai Pemeriksaan** yang memanggil `POST /projects/{id}/runs`. Bila unggahan gagal, proyek yang sudah dibuat dipakai ulang agar tidak ada proyek ganda. `POST /projects/{id}/runs` juga dipakai untuk pemeriksaan ulang dari chat setelah run selesai; proyek berstatus `draft`, `needs_revision`, atau `submitted` diizinkan bila tidak ada run aktif, dan versi draf terbaru (termasuk revisi) dipakai.
- Respons `202`:

```json
{ "run_id": "…", "status": "queued", "created_at": "…" }
```

Galat: `409 CONSENT_REQUIRED`, `409 MISSING_DOCUMENTS` (`details.missing`), `409 RUN_IN_PROGRESS`, `400 VALIDATION_ERROR`.

#### `GET /runs/{run_id}`

```json
{
  "id": "…",
  "project_id": "…",
  "status": "awaiting_approval",
  "goal": "…",
  "plan": [ { "step": 1, "action": "measure_format", "label": "Mengukur format draf" } ],
  "penggugur_open": 3,
  "catatan_open": 5,
  "readiness_score": 15,
  "error": null,
  "started_at": "…",
  "finished_at": null
}
```

#### `GET /runs/{run_id}/events`

- Tanpa `stream`: daftar event dengan paginasi + `?after_seq=`. Bentuk respons `{"items":[RunEvent],"total":3,"limit":100,"offset":0}`; `limit` bawaan 100, maksimum 500.
- Dengan `stream=1`: `text/event-stream`.
- Autentikasi SSE: klien memakai `fetch` streaming dengan header `Authorization`, bukan `EventSource`; alternatifnya minta token khusus lewat `POST /runs/{run_id}/stream-token` lalu kirim `?token=…`. Token berlaku 30 detik, sekali pakai untuk membuka satu koneksi, terikat pada satu run, dan tidak boleh masuk log.

Format SSE:

```text
id: 42
event: run_event
data: {"seq":42,"type":"tool_call","tool_name":"measure_format","message":"Mengukur format DOCX","payload":{"confidence":"pasti"},"created_at":"2026-12-12T08:30:00Z"}

```

- Heartbeat `event: ping` setiap 15 detik.
- Klien dapat menyambung ulang dengan `Last-Event-ID` atau `after_seq`. Bila keduanya dikirim, `after_seq` menang.
- Event terakhir bertipe `status` dengan `payload.status` terminal (`completed`, `failed`, `cancelled`, `rejected`).
- Event **tidak** memuat teks proposal. Maksimum `payload` 4 KB dan `message` 300 karakter per event; pelanggaran ditolak sebelum masuk basis data.
- `tool_call` dan `tool_result` dikirim berurutan, satu panggilan aktif per `tool_name`; `duration_ms` hanya ada di `tool_result`.
- `thought` (aditif 1.0.25) dikirim sebelum `tool_call`/`plan` terkait. Payload `{"source", "summary", "planner"}`: `source` nama node, `summary` ringkasan keputusan model tanpa isi proposal, `planner` `"model"` atau `"fallback_deterministic"`. Klien lama mengabaikan tipe yang tidak dikenal.
- `plan` (aditif 1.0.26) membawa `plan` lengkap, `planner` `"model"` atau `"fallback_deterministic"`, dan saat fallback `reason` berisi kode alasan (`provider_not_configured`, `model_call_failed`, `invalid_plan_payload`, `no_valid_steps`). Tiap langkah model dapat membawa `reason` singkat; langkah fallback memakai `reason` kosong.
- Degradasi model AI (aditif 1.0.30) dikirim sebagai event `status` tanpa medan `status`, dengan payload `{"kind": "llm_degraded", "degraded": true, "code": "..."}` dan pesan `Model AI tidak dapat dihubungi; pemeriksaan berlanjut tanpa penalaran model.` Event dicatat paling banyak sekali per run; run tetap berlanjut dengan fallback deterministik. Klien menampilkan badge "Mode tanpa model AI" dan menghapusnya saat run berikutnya berhasil memakai model.
- Penomoran `seq` unik per run dan tidak pernah bolong. Backend memeriksa ulang basis data saat antrean sepi, sehingga event dari proses lain (seed atau replay) tetap sampai ke klien.

Medan payload aditif panel pelacakan 2.6 (disetujui APIP pada kontrak 1.0.5):

| Jenis event | Medan payload | Arti |
|---|---|---|
| `plan` | `step`, `status` | Satu langkah berubah status; `status` salah satu `pending`, `running`, `done`, `skipped` |
| `plan` | `plan`, `planner`, `reason` | Rencana lengkap dan jalur perencana (`model` atau `fallback_deterministic`); `reason` kode alasan fallback |
| `tool_call`, `tool_result` | `status`, `duration_ms` | Status panggilan dan durasinya dalam milidetik |
| `tool_result` | `progress.checked_refs`, `progress.total_refs` | Jumlah rujukan yang sudah diperiksa dan totalnya |
| `tool_result` | `extraction`, `reason` | Jalur ekstraksi `build_checklist` (`table`, `model`, `fallback`) dan alasan fallback bila ada |
| `tool_result`, `status` | `eta_seconds` | Perkiraan sisa waktu; `null` atau tidak ada berarti UI tidak menampilkan ETA |
| `status` | `kind`, `degraded`, `code` | Degradasi model AI (`kind: "llm_degraded"`, `degraded: true`) tanpa mengubah status run |
| `gate` | `gate` | `1` untuk Peninjauan Hasil |

Bila medan ini tidak ada, frontend menyembunyikan bagian terkait dan tidak mengarang nilai progres.

Implementasi backend 2.6 memakai tiga perintah pengembangan, semuanya data sintetis: `make migrate` menjalankan Alembic, `make seed-demo` memuat akun demo + satu proyek + satu run `awaiting_approval` + riwayat event dari `fixtures/api/tracking/demo_run.json`, dan `make replay-demo` memutar ulang skenario dengan jeda ke **run baru** (run lama ditutup dengan event `status`), sehingga klien yang sudah memegang `seq` lama tidak membeku. Replay bukan endpoint produksi.

#### `POST /runs/{run_id}/stream-token`

Pemilik proyek. Membuat token sementara untuk `EventSource`.

Respons `200`:

```json
{ "token": "…", "expires_at": "2026-12-12T08:31:00Z" }
```

- Token terikat pada `run_id`, berlaku 30 detik, sekali pakai, dan hanya untuk endpoint SSE. Klien meminta token baru untuk setiap penyambungan ulang.
- Galat: `403 FORBIDDEN`, `404 NOT_FOUND`, `409 RUN_NOT_ACTIVE`.

#### `POST /runs/{run_id}/cancel`

Pemilik. Status `queued`/`running`/`awaiting_approval` → `cancelled`. Respons `202`. Pekerjaan yang sudah menulis berkas tidak dihapus, tetapi tidak ada pengiriman.

### 5.7 Temuan

#### `GET /runs/{run_id}/findings`

Filter: `severity`, `status`, `confidence`. Urut severity (`penggugur` dulu) lalu `created_at`.

```json
{
  "items": [
    {
      "id": "…",
      "code": "MARGIN_KIRI_MIN",
      "title": "Margin kiri kurang dari 3 cm",
      "description": "Panduan meminta margin kiri minimal 3 cm. Draf memakai 2,54 cm pada bagian 1.",
      "severity": "penggugur",
      "confidence": "pasti",
      "evidence": {
        "guide_page": 12,
        "draft_page": null,
        "draft_locator": { "section": 0, "paragraph": 7, "char": 0 },
        "excerpt": "…potongan singkat…"
      },
      "status": "open",
      "proposal": { "action": "set_margin", "params": { "side": "left", "cm": 3.0 } }
    }
  ],
  "total": 1, "limit": 20, "offset": 0
}
```

`excerpt` hanya dikembalikan untuk pemilik proyek yang bersesi.

#### `GET /findings/{finding_id}`

Objek temuan tunggal. Hanya pemilik proyek terkait.

> Catatan konsumsi frontend Ruang Kerja 2.9 (15 Des 2026, aditif, belum ditinjau APIP): frontend membaca daftar temuan dari `GET /runs/{run_id}/findings` dan memetakan `severity`, `confidence`, `evidence.guide_page`/`draft_page`/`excerpt`, serta `proposal.action` ke kartu bukti dan label keyakinan tanpa medan wajib baru. Bila endpoint temuan belum tersedia di backend, frontend sementara memakai ringkasan `findings` dari `GET /runs/{run_id}/approvals` beserta pemberitahuan bahwa halaman bukti dan label keyakinan belum tersedia; kontrak ini tidak berubah. Tanda revisi pada modal 2.9 hanya state peramban: tidak menulis ke server, tidak mengubah berkas asli, dan tidak menembus Peninjauan Hasil.

### 5.8 Referensi

#### `GET /projects/{project_id}/references`

Filter: `status`, `q`. Urut `created_at`.

```json
{
  "items": [
    {
      "id": "…",
      "raw_text": "Santoso, B. (2021). …",
      "doi": "10.1234/contoh.2021",
      "title": "…",
      "authors": "Santoso, B.",
      "year": 2021,
      "journal": "Jurnal Contoh",
      "status": "review",
      "verified_via": null,
      "metadata_match": { "title": 0.42, "authors": 0.30, "journal": 0.20, "year_match": false },
      "retraction_note": null,
      "replacement": null,
      "checked_at": "…"
    }
  ],
  "total": 1, "limit": 20, "offset": 0
}
```

`replacement` (aditif 1.0.27) berisi usulan pengganti untuk referensi `problem` (atau `not_found`): `{ "candidates": [...], "searched_sources": [...], "none_found": boolean, "reason": "retracted|not_found" }`. Usulan tidak mengubah `status`, `doi`, atau `raw_text` referensi.

`metadata_match` berisi `title`, `authors`, `journal` (skor 0–1 dari rapidfuzz) dan `year_match` (boolean). `verified` hanya bila `title ≥ 0,90`, `authors ≥ 0,80`, `journal ≥ 0,80`, dan `year_match` benar. Ditemukan tetapi salah satu gagal menjadi `review`; `problem` hanya untuk artikel yang ditarik.

Skor `authors` membandingkan nama keluarga kandidat dengan kata pada penulis yang ditulis; format `Keluarga, Inisial` memakai bagian sebelum koma sebagai nama keluarga.

`POST /references/{reference_id}/reverify` hidup sejak 4.5 memakai antrean `monitoring_jobs` yang sama dengan pemantauan pascapengajuan. Permintaan tidak menunggu jaringan: job referensi dibuat atau diperbarui dengan `next_run_at` sekarang, lalu penjadwal memanggil `query_crossref` dengan `force_refresh=true`. Referensi berstatus apa pun boleh diverifikasi ulang oleh pemilik proyek.

#### `POST /references/{reference_id}/reverify`

Pemilik proyek. Menjadwalkan verifikasi ulang satu referensi. Respons `202` `{ "reference_id": "…", "job_status": "queued" }`.

- Baris `monitoring_jobs` untuk referensi itu dibuat bila belum ada, atau diaktifkan ulang dengan `next_run_at` sekarang.
- Endpoint menulis jejak audit `reference.reverified` tanpa isi proposal.
- Galat: `403 FORBIDDEN` (bukan pemilik), `404 NOT_FOUND`.

#### `GET /references/{reference_id}/attempts`

Rantai verifikasi per referensi untuk layar audit (`referensi-ui/15` dan `17`). Urut `created_at` naik. Hanya pemilik proyek.

```json
{
  "items": [
    { "source": "crossref", "query": "10.1234/contoh.2021", "found": false, "http_status": 404, "latency_ms": 340, "error_code": null, "created_at": "…" },
    { "source": "openalex", "query": "…", "found": false, "http_status": 200, "latency_ms": 280, "error_code": null, "created_at": "…" },
    { "source": "doaj", "query": "…", "found": true, "http_status": 200, "latency_ms": 410, "error_code": null, "created_at": "…" }
  ],
  "total": 3, "limit": 20, "offset": 0
}
```

Bila sumber tidak terjangkau, entri memuat `error_code` (`UPSTREAM_TIMEOUT`, `UPSTREAM_UNAVAILABLE`) dan frontend menampilkan tombol coba ulang.

> Catatan 2.9 (aditif): frontend menampilkan panel gangguan layanan pustaka bila percobaan terakhir ketiga sumber (Crossref, OpenAlex, DOAJ) semuanya gagal dengan penanda gangguan (`error_code`, status 5xx, atau tanpa respons) tanpa satu pun menemukan artikel; kegagalan sebagian tetap tampil per chip sumber. Tombol “Coba Cek Ulang Pustaka” memanggil `POST /references/{reference_id}/reverify` dan menampilkan status antrean dari respons `202`.

#### `GET /projects/{project_id}/references/summary`

```json
{ "verified": 10, "review": 4, "problem": 1, "total": 15 }
```

### 5.9 Peninjauan Hasil

#### `GET /runs/{run_id}/approvals`

Hanya pemilik proyek. Mengembalikan keadaan Peninjauan Hasil yang sedang menunggu keputusan beserta temuan `open` dan pratinjau revisi. Endpoint ini dipertahankan untuk run warisan; alur baru memutuskan temuan otomatis dan tidak berhenti di `awaiting_approval`.

```json
{
  "run_id": "…",
  "status": "awaiting_approval",
  "pending_approval": true,
  "findings": [ { "finding_id": "…", "title": "…", "severity": "penggugur", "suggested_action": "…" } ],
  "revisions_preview": [ { "finding_id": "…", "element": "margin_kiri", "before": "2,54 cm", "after": "3,00 cm" } ],
  "replacement_proposals": [ { "reference_id": "…", "title": "…", "status": "problem", "replacement": { "candidates": [], "searched_sources": ["crossref", "openalex"], "none_found": true, "reason": "retracted" } } ]
}
```

`replacement_proposals` (aditif 1.0.27) memuat usulan pengganti untuk referensi yang memiliki `replacement` terisi. Medan ini informatif dan bukan target keputusan Peninjauan Hasil; tidak ada gerbang baru.

#### `POST /runs/{run_id}/final-approval`

Pemilik proyek (peneliti). Wajib `Idempotency-Key`. Endpoint manual dipertahankan untuk run warisan `awaiting_approval`. Semua temuan berstatus `open` harus diputuskan. Keputusan per temuan.

```json
{
  "decisions": [
    { "finding_id": "…", "decision": "accept", "note": null },
    { "finding_id": "…", "decision": "edit", "edited_payload": { "action": "set_margin", "params": { "side": "left", "cm": 3.0 } }, "note": "Gunakan 3 cm." },
    { "finding_id": "…", "decision": "reject", "note": "Sudah sesuai gaya kampus." }
  ]
}
```

- `decision` hanya `accept`, `edit`, atau `reject`; tidak ada `authorize` dan tidak ada Gerbang 2.
- `edit` wajib menyertakan `edited_payload` berupa objek aksi lengkap (`action` + `params`) yang lolos skema §6.11.
- `accept` pada temuan tanpa `proposal` hanya menandai diterima; tidak ada yang ditulis ke berkas.
- Bila semua keputusan `reject` atau tidak ada temuan yang dapat dieksekusi, agen tetap menulis revisi baru tanpa perubahan dan membangun paket final.
- Bila run tidak memiliki temuan, kirim `{ "decisions": [] }`; endpoint mencatat audit `final_approval_skipped_no_findings` dan melanjutkan agen.
- Setelah seluruh keputusan sah, agen menjalankan `execute_revisions` lalu `package_and_send`; run menjadi `completed` dan proyek `submitted` bila paket terkirim.
- Respons `202` `{ "run_id": "…", "status": "running" | "completed" | "failed" | "awaiting_approval" }`. Bila graf gagal dilanjutkan setelah commit, status dikembalikan `awaiting_approval` dan kegagalan dicatat pada event `error` berkode `APPROVAL_RESUME_FAILED`.
- Replay idempotensi (1.0.36): bila `Idempotency-Key` sama dan isi sama dikirim ulang, server mengembalikan respons tersimpan dengan status yang sama dan medan aditif `"replayed": true`. Respons pertama tidak memuat medan `replayed`. Frontend menampilkan pesan "Keputusan sudah tersimpan sebelumnya." dan tidak menulis ulang keputusan.
- Galat: `400 VALIDATION_ERROR`, `422 POLICY_VIOLATION`, `409 INCOMPLETE_APPROVAL` (`details.missing_finding_ids`), `409 ALREADY_DECIDED`, `409 APPROVAL_NOT_PENDING`, `409 IDEMPOTENCY_CONFLICT`, `403 FORBIDDEN`.

**Transisi `findings.status`.** Keputusan Peninjauan Hasil mengubah status temuan dalam transaksi yang sama:

| Keputusan | Status baru |
|---|---|
| `accept` | `accepted` |
| `edit` | `edited` (payload tervalidasi disimpan) |
| `reject` | `rejected` |
| Temuan dari run lama yang kodenya tidak muncul lagi di run baru | `fixed` (diisi oleh `check_compliance`) |

`INCOMPLETE_APPROVAL` berarti masih ada temuan `status=open` pada run itu. `ALREADY_DECIDED` berarti keputusan dikirim ulang dengan nilai berbeda atau temuan sudah diputuskan. Keputusan hanya dicatat sekali; mengirim keputusan identik dua kali mengembalikan `202` yang sama (idempoten).

**Catatan implementasi.** `edited_payload` dinormalkan sebelum disimpan: hanya `action` dan `params` menurut §6.11, nilai numerik diubah ke bentuk bakunya, medan asing dibuang. Payload yang tidak lolos skema menghasilkan `422 POLICY_VIOLATION` dan tidak ada baris `approvals` yang ditulis. Bila graf gagal dilanjutkan setelah commit, keputusan tetap tersimpan, status run kembali ke `awaiting_approval` sesuai §8.4 butir 5, kegagalan dicatat sebagai event `error` berkode `APPROVAL_RESUME_FAILED` tanpa isi proposal, dan kiriman ulang dengan `Idempotency-Key` yang sama mengembalikan respons pertama. Bila semua temuan sudah diputuskan dan agen berhasil dilanjutkan, respons `202` memuat status akhir yang sebenarnya (`running`, `completed`, atau `failed`).

**Alur otomatis 1.0.35.** Node `final_approval` tidak lagi memanggil `interrupt()`. Bila keputusan belum lengkap, agen memanggil layanan keputusan otomatis lalu melanjutkan graf sampai `END`. Setiap temuan `open` menjadi `accepted` dengan baris `approvals` gate 1 bertarget temuan, keputusan `accept`, aktor pemilik proyek (peran `peneliti`), dan catatan `Diputuskan otomatis oleh sistem.`; temuan warisan yang tidak konsisten dilengkapi atau dinormalkan agar `final_approval_complete` benar. Audit `final_approval.decided` memuat `metadata.auto: true` beserta jumlah `accepted`, `edited`, dan `rejected`. Run tanpa temuan mencatat audit `final_approval_skipped_no_findings` tanpa baris `approvals`. Alur baru tidak menghasilkan event `gate`, tidak mengubah run ke `awaiting_approval`, dan tetap menjaga `run.status = running` sampai revisi serta paket selesai. Keputusan otomatis idempoten dan tidak menduplikasi `approvals`, audit, atau event.

`revisions_preview[].element` memakai nama unsur yang sama dengan `write_revision` (`margin_kiri`, `margin_kanan`, `margin_atas`, `margin_bawah`, `jenis_huruf`, `ukuran_huruf`, `spasi_baris`, `gaya_sitasi`). `before` diisi potongan bukti sampai 300 karakter (dipotong 120 karakter untuk tampilan) karena nilai terukur tersimpan pada `revisions.diff` setelah subfase 4.1.

#### `POST /runs/{run_id}/send`

Tidak dipakai frontend normal; hanya untuk mengulang pengiriman paket yang gagal setelah Peninjauan Hasil lengkap. Memerlukan `Idempotency-Key`. Run harus berstatus `failed`; pengiriman ulang pada run yang sudah `completed` ditolak agar paket tidak terkirim ganda. Galat: `409 APPROVAL_REQUIRED` (keputusan Peninjauan Hasil belum lengkap), `409 RUN_NOT_ACTIVE`.

> Catatan konsumsi frontend Peninjauan Hasil: layar `/projects/[projectId]/persetujuan` membaca `findings` dan `revisions_preview` dari `GET /runs/{run_id}/approvals`, lalu memakai `GET /projects/{project_id}/revisions` dan `GET /revisions/{revision_id}/diff` untuk diff revisi nyata. Untuk run `completed`, layar memuat temuan selesai lewat `GET /runs/{run_id}/findings` dan mengenali keputusan otomatis dari audit (`final_approval.decided` ber-`metadata.auto: true` atau `final_approval_skipped_no_findings`) lalu menampilkannya baca-saja. Peneliti menyimpan keputusan lewat `POST /runs/{run_id}/final-approval` dengan `Idempotency-Key` dan `edited_payload` §6.11 untuk run warisan `awaiting_approval`; tombol "Setujui Semua" hanya muncul di state itu dan memakai endpoint yang sama dengan seluruh temuan `accept`. Backend memeriksa pemilik proyek, kelengkapan keputusan, dan validasi payload. Tidak ada tombol yang menulis permanen atau mengirim sebelum persetujuan tercatat; replay menampilkan pesan "Keputusan sudah tersimpan sebelumnya." Mulai 27 Des 2026 daftar temuan tidak lagi memakai tanda centang per temuan dan layar tidak lagi menampilkan kartu atau dialog unggah pengesahan opsional; endpoint unggah dokumen `kind=endorsement` tetap tersedia di backend demi kompatibilitas.

> Catatan pagination sisi klien (26 Des 2026, tanpa perubahan kontrak): daftar temuan Peninjauan Hasil, temuan dan rujukan Ruang Kerja, proyek Beranda, linimasa versi, jejak audit, serta pemantauan pustaka dipaginasi 10 entri per halaman di frontend. Data yang dimuat tetap dibatasi 100 entri per halaman. Bila kebutuhan melebihi batas itu, tambahkan parameter `limit`/`offset` aditif pada `GET /runs/{run_id}/approvals` dengan tetap mempertahankan bentuk `findings` yang kompatibel; jalur server-side belum dibuat dan dicatat sebagai tindak lanjut.

### 5.10 Revisi dan diff

#### `GET /projects/{project_id}/revisions`

```json
{ "items": [ { "id": "…", "run_id": "…", "status": "draft", "base_document_id": "…", "output_document_id": "…", "created_at": "…" } ], "total": 1, "limit": 20, "offset": 0 }
```

#### `GET /revisions/{revision_id}/diff`

```json
{
  "revision_id": "…",
  "base": { "document_id": "…", "version_label": "v2", "filename": "proposal_v2.docx" },
  "output": { "document_id": "…", "version_label": "v3", "filename": "proposal_v3.docx" },
  "changes": [
    {
      "finding_id": "…",
      "element": "margin_kiri",
      "locator": { "section": 0 },
      "before": "2,54 cm",
      "after": "3,00 cm",
      "confidence": "pasti"
    }
  ],
  "summary": { "changed": 4, "skipped": 1, "warnings": 0 }
}
```

#### `GET /revisions/{revision_id}/file`

Mengunduh berkas revisi (DOCX baru). Berkas asli tidak pernah berubah.

Status revisi: `draft` saat ditulis. `approved` dan `rejected` dipertahankan pada enum untuk data lama; alur Peninjauan Hasil tunggal tidak mengubah status revisi. Versi keluaran selalu nomor draf berikutnya (v2 → v3) dan tidak pernah menimpa berkas asli.

Ketiga endpoint hanya dapat dibaca pemilik proyek; pihak lain mendapat `403 FORBIDDEN`. Daftar revisi mendukung `limit` (1–100, bawaan 20) dan `offset`. `GET /revisions/{id}/diff` mengembalikan setiap perubahan per bagian dokumen (`locator.section`, indeks mulai 0) dengan `before`/`after` berformat tampilan dan `confidence` asli temuan. `GET /revisions/{id}/file` mengembalikan `404 NOT_FOUND` bila dokumen hilang dan `410 GONE` bila berkas sudah dibersihkan masa simpan.

### 5.11 Riwayat, audit, pemantauan

#### `GET /projects/{project_id}/runs`

Daftar run untuk linimasa versi. Hanya pemilik proyek. Urut `created_at` menurun: versi terbaru lebih dulu. Paginasi `limit` dan `offset` seperti §1.5.

```json
{
  "items": [
    { "id": "…", "status": "completed", "created_at": "…", "penggugur_open": 1, "catatan_open": 2, "finding_count": 3, "readiness_score": 70, "revision_id": "…", "version_label": "v3", "document_format": "docx", "filename": "proposal_v3.docx", "base_document_id": "…", "output_document_id": "…", "is_final": true, "finding_codes": ["MARGIN_KIRI_MIN"], "fixed_codes": ["SPASI_BARIS", "SITASI_TANPA_RUJUKAN"] }
  ],
  "total": 1, "limit": 20, "offset": 0
}
```

Progres antarversi dihitung dari `findings.code`: kode yang sama dianggap isu yang sama. Frontend menampilkan jumlah temuan per run dan kode yang sudah hilang.

Medan aditif (versi 1.0.12, tidak memutus konsumen lama):

| Medan | Tipe | Arti |
|---|---|---|
| `finding_codes` | array string | Kode temuan yang muncul pada run itu, terurut. |
| `fixed_codes` | array string | Kode dari run sebelumnya yang tidak muncul lagi di run ini; "kode yang sudah hilang". Run pertama selalu kosong. |

Medan aditif (versi 1.0.19, tidak memutus konsumen lama):

| Medan | Tipe | Arti |
|---|---|---|
| `finding_count` | integer | Jumlah temuan penggugur dan catatan yang masih terbuka pada run. |
| `version_label` | string atau null | Label versi dokumen efektif; memakai dokumen keluaran revisi bila ada. |
| `document_format` | string atau null | `docx` atau `pdf`, dibaca dari MIME dokumen efektif. |
| `filename` | string atau null | Nama berkas dokumen efektif. |
| `base_document_id` | string atau null | Dokumen draf yang menjadi dasar pemeriksaan. |
| `output_document_id` | string atau null | Dokumen keluaran revisi bila run menghasilkan versi baru. |
| `is_final` | boolean | `true` bila run selesai dan memiliki revisi keluaran. |

Frontend tidak menebak versi dari urutan waktu. Label dan relasi selalu berasal dari dokumen serta revisi yang tercatat.

**Pencatatan memori antarversi.** Saat triase run baru menyimpan skor kesiapan (subfase 3.4), temuan run sebelumnya yang kodenya tidak muncul lagi di run baru diubah statusnya menjadi `fixed` dalam transaksi yang sama (kontrak §5.9). Dengan begitu `GET /runs/{id}/findings?status=fixed` dan `fixed_codes` pada linimasa membaca fakta yang sama. Pemanggilan ulang bersifat idempoten: temuan yang sudah `fixed` tidak diubah lagi.

#### `GET /projects/{project_id}/artifacts`

Daftar berkas keluaran (`revision_docx`, `report_pdf`, `package_zip`). Hanya pemilik proyek.

```json
{ "items": [ { "id": "…", "run_id": "…", "kind": "report_pdf", "sha256": "…", "size_bytes": 204800, "created_at": "…" } ], "total": 1, "limit": 20, "offset": 0 }
```

`run_id` bernilai `null` bila artifact tidak terikat run.

#### `GET /artifacts/{artifact_id}/file`

Mengunduh artifact. Berlaku aturan unduh §5.5 (header `Authorization`, bukan tautan langsung). Artifact `report_pdf` dibuat server-side setelah paket final terkirim. Isinya memuat identitas proyek, ringkasan kepatuhan, perubahan format, keputusan persetujuan, waktu aktivitas, dan penafian. Isi proposal, alasan bebas, dan kutipan temuan tidak masuk PDF.

#### `GET /projects/{project_id}/audit`

Amplop daftar. Setiap entri: `{ "id", "action", "actor": { "id", "full_name", "role" }, "target_type", "target_id", "metadata", "created_at" }`. Tidak memuat isi proposal.

```json
{
  "items": [
    {
      "id": "42",
      "action": "final_approval.decided",
      "actor": { "id": "…", "full_name": "Rani Peneliti", "role": "peneliti" },
      "target_type": "run",
      "target_id": "…",
      "metadata": { "accepted": 4, "edited": 1, "rejected": 0 },
      "created_at": "…"
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

Aktor sistem memakai `{ "id": null, "full_name": "Sistem Telisik", "role": null }`. Metadata memakai daftar medan aman per aksi; teks proposal, excerpt, isi temuan, dan catatan bebas dibuang saat ditulis maupun dibaca. Baris dengan aksi di luar daftar kanonik §8.5 tidak ditampilkan, sehingga data audit lama yang berisiko tidak bocor ke antarmuka.

#### `GET /projects/{project_id}/monitoring`

```json
{
  "jobs": [ { "reference_id": "…", "next_run_at": "…", "last_run_at": "…", "last_status": "verified" } ],
  "alerts": [ { "id": "…", "kind": "retraction", "message": "Artikel ditarik oleh penerbit.", "acknowledged_at": null, "created_at": "…" } ]
}
```

#### `POST /projects/{project_id}/monitoring/run-now`

Pemilik. Menjalankan pemeriksaan pemantauan segera (untuk demo). Respons `202`.

#### `POST /monitoring-alerts/{alert_id}/acknowledge`

Pemilik. Respons `204`.

**Catatan implementasi 4.5.** Penjadwal `schedule_monitoring` (§6.13) membuat job saat paket final berhasil dikirim dan proyek berpindah ke `submitted`. `GET /projects/{id}/monitoring` mengembalikan setiap job dengan medan aditif `reference_id`, `next_run_at`, `last_run_at`, `last_status`, dan `is_active`; setiap alert memuat `reference_id`, `kind`, `message`, `acknowledged_at`, dan `created_at`. `POST /monitoring/run-now` hanya untuk pemilik proyek `submitted`; tanpa status itu respons `409 APPROVAL_REQUIRED`. Pemeriksaan berjalan sinkron di proses yang sama, sehingga respons `202` memuat angka sebenarnya `checked` dan `alerts_created`, bukan `queued` yang belum diproses. Job nonaktif ketika referensi berhenti `verified` (misalnya ditarik) atau tidak punya DOI. Alert `retraction` dan `source_unavailable` dibuat sekali per referensi selama alert sejenis belum diakui; tidak ada alert duplikat.

**Catatan implementasi 3.7.** Endpoint audit, artifact, hapus proyek, dan lampiran PDF hidup. Audit lifecycle `project.created`, `consent.granted`, `document.uploaded`, `run.started`, `run.completed`, `run.failed`, dan `run.cancelled` ditulis dalam transaksi yang sama dengan perubahan domain. `DELETE /projects/{id}` hanya untuk pemilik; berkas proyek dan seluruh baris anak dihapus. Pembersihan retensi idempoten berjalan saat startup lalu setiap 02.00 WIB. Artifact PDF dibuat memakai ReportLab setelah pengiriman final dan memakai font Vera untuk teks Indonesia. Jejak audit dan PDF tidak memuat isi proposal.

### 5.12 Percakapan Ruang Kerja

Percakapan hanya untuk pemilik proyek yang bersesi (`403 FORBIDDEN` untuk pengguna lain atau tamu).

#### `GET /projects/{project_id}/chat`

Mengembalikan riwayat percakapan urut terlama lebih dulu. Parameter `limit` (default 50, maksimum 100) dan `offset` (default 0).

```json
{
  "items": [
    { "id": "…", "role": "user", "content": "Fokuskan pemeriksaan pada margin.", "created_at": "2026-12-31T08:00:00Z" },
    { "id": "…", "role": "assistant", "content": "Siap, saya catat fokusnya.", "created_at": "2026-12-31T08:00:01Z" }
  ],
  "total": 2,
  "limit": 50,
  "offset": 0
}
```

#### `POST /projects/{project_id}/chat`

Menyimpan pesan pengguna, meminta keputusan agen (`reply`, `goal`, `action`), dan memulai run bila pengguna eksplisit meminta. Tidak wajib `Idempotency-Key`; pesan yang sama tetap tercatat sebagai pesan baru.

```json
{ "message": "Hasil masih kurang. Periksa ulang sitasi dan margin." }
```

Respons `201`:

```json
{
  "user_message": { "id": "…", "role": "user", "content": "…", "created_at": "…" },
  "assistant_message": { "id": "…", "role": "assistant", "content": "…", "created_at": "…" },
  "goal": "Periksa ulang sitasi dan margin.",
  "action": "rerun",
  "run_id": "…"
}
```

- `action` salah satu `none`, `start_run`, `rerun`. `start_run` dipakai sebelum ada run; `rerun` dipakai setelah run selesai. `run_id` bernilai `null` bila tidak ada run yang dimulai.
- Bila model tidak tersedia atau gagal, sistem memakai fallback deterministik: balasan yang meminta pengguna menekan **Mulai Pemeriksaan**, `action: none`, dan `goal` diperbarui dari pesan pengguna. Pesan dan tujuan tetap tersimpan.
- Bila aksi memulai run ditolak validasi (mis. masih ada run aktif, proyek terkunci, atau dokumen belum lengkap), backend membalas `201` dengan `action: "none"`, `run_id: null`, dan balasan indikatif yang menyebut alasannya; pesan tetap tersimpan.
- Pesan maksimum 2000 karakter; `goal` maksimum 1000 karakter. Isi pesan tidak pernah ditulis ke log aplikasi.
- Pemeriksaan ulang memakai draf terbaru (termasuk berkas revisi), menghasilkan revisi/paket/laporan baru untuk run baru, dan tidak menimpa artefak maupun riwayat run lama. Invarian Peninjauan Hasil otomatis, `APPROVAL_REQUIRED`, larangan menimpa berkas asli, dan larangan menulis isi proposal ke log tetap berlaku.

### 5.13 Daftar kode galat

| HTTP | Kode | Arti |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Medan tidak valid |
| 400 | `CONSENT_DECLINED` | Persetujuan data ditolak |
| 400 | `INVALID_RESET_TOKEN` | Token pemulihan tidak valid |
| 401 | `UNAUTHENTICATED` | Token tidak ada/kedaluwarsa |
| 401 | `INVALID_CREDENTIALS` | Surel atau kata sandi salah |
| 401 | `STREAM_TOKEN_INVALID` | Token SSE tidak valid atau kedaluwarsa |
| 403 | `FORBIDDEN` | Peran/pemilik tidak berhak |
| 403 | `DATA_POLICY_RESTRICTED` | Server `synthetic_only`: unggah dokumen ditutup, data sintetis hanya lewat `make seed` |
| 404 | `NOT_FOUND` | Sumber daya tidak ada |
| 409 | `EMAIL_TAKEN` | Surel sudah terdaftar |
| 409 | `CONSENT_REQUIRED` | Persetujuan data belum diberikan |
| 409 | `MISSING_DOCUMENTS` | Panduan/draf belum lengkap |
| 409 | `RUN_IN_PROGRESS` | Sudah ada run aktif |
| 409 | `RUN_NOT_ACTIVE` | Token SSE diminta untuk run yang tidak aktif |
| 409 | `DUPLICATE_DOCUMENT` | Berkas identik sudah ada |
| 409 | `PROJECT_LOCKED` | Proyek sudah dikirim |
| 409 | `INCOMPLETE_APPROVAL` | Masih ada temuan belum diputuskan |
| 409 | `ALREADY_DECIDED` | Keputusan sudah ada |
| 409 | `APPROVAL_NOT_PENDING` | Peninjauan Hasil tidak sedang menunggu |
| 409 | `APPROVAL_REQUIRED` | Aksi permanen tanpa Peninjauan Hasil lengkap |
| 409 | `IDEMPOTENCY_CONFLICT` | Kunci idempotensi dipakai isi berbeda |
| 410 | `GONE` | Data sudah dihapus/kedaluwarsa |
| 413 | `FILE_TOO_LARGE` | Melebihi `MAX_UPLOAD_MB` (default 10 MB) |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | Format berkas tidak didukung |
| 422 | `FILE_UNREADABLE` | Berkas rusak/tidak dapat diparsing |
| 422 | `POLICY_VIOLATION` | Aksi di luar daftar revisi yang diizinkan |
| 429 | `RATE_LIMITED` | Melebihi batas |
| 500 | `INTERNAL` | Galat tak terduga |
| 502 | `UPSTREAM_UNAVAILABLE` | Layanan metadata gagal |
| 503 | `DEPENDENCY_UNAVAILABLE` | Basis data/penyimpanan gagal |
| 504 | `UPSTREAM_TIMEOUT` | Layanan metadata melewati batas waktu |

### 5.14 Transisi status

**Proyek**

| Pemicu | Dari | Ke |
|---|---|---|
| `POST /projects` | — | `draft` |
| `POST /projects/{id}/runs` | `draft`, `needs_revision` | `checking` |
| Triase run menghasilkan minimal satu temuan | `checking` | `needs_revision` |
| Peninjauan Hasil lengkap, agen menulis revisi dan paket terkirim | `checking`, `needs_revision` | `submitted` |
| Run `failed` | `checking` | `needs_revision` bila sudah ada temuan; selain itu `draft` |
| Run `cancelled` | `checking`, `needs_revision` | `needs_revision` bila ada temuan; selain itu `draft` |
| `DELETE /projects/{id}` | semua | baris dihapus |
| Retensi habis | semua | baris dihapus |

`archived` dicadangkan untuk proyek terkirim yang tidak aktif; belum ada endpoint arsip pada MVP.

**Run**

| Pemicu | Dari | Ke |
|---|---|---|
| `POST /runs` | — | `queued` |
| Worker mulai | `queued` | `running` |
| Node `final_approval` memutuskan temuan otomatis (alur baru) | `running` | `running` (tetap, tanpa `awaiting_approval`) |
| Node `final_approval` interrupt (run warisan) | `running` | `awaiting_approval` |
| `POST /runs/{id}/final-approval` diterima (run warisan) | `awaiting_approval` | `running` |
| Paket terkirim dan audit selesai | `running` | `completed` |
| Galat tak terpulihkan | `queued`, `running`, `awaiting_approval` | `failed` |
| `POST /runs/{id}/send` berhasil setelah gagal | `failed` | `completed` |
| `POST /runs/{id}/cancel` | `queued`, `running`, `awaiting_approval` | `cancelled` |

Status `rejected` dipertahankan di enum untuk data lama dan tidak dihasilkan oleh alur Peninjauan Hasil tunggal. `awaiting_approval` hanya dipertahankan untuk run warisan; alur baru bergerak dari `running` ke `completed` atau `failed`. Setiap transisi menulis `run_events` bertipe `status` dan memperbarui `projects.status` dalam transaksi yang sama.

---

---

## 6. Kontrak Dua Belas Alat

### 6.0 Amplop alat dan tipe bersama

Setiap alat mengembalikan amplop yang sama. Amplop ini dipakai agen dan event internal; API publik tidak mengekspos amplop mentah kecuali dinyatakan.

```json
{
  "ok": true,
  "tool": "measure_format",
  "data": {},
  "error": null,
  "meta": { "duration_ms": 120, "cached": false }
}
```

```json
{
  "ok": false,
  "tool": "query_crossref",
  "data": null,
  "error": { "code": "UPSTREAM_TIMEOUT", "message": "Crossref tidak merespons.", "retryable": true },
  "meta": { "duration_ms": 8000, "cached": false }
}
```

Tipe bersama:

```json
{
  "Rule": {
    "id": "uuid|null",
    "code": "MARGIN_KIRI_MIN",
    "title": "Margin kiri minimal 3 cm",
    "category": "format",
    "requirement": "Margin kiri halaman minimal 3 cm.",
    "check_method": "pasti",
    "severity": "penggugur",
    "guide_page": 12,
    "params": { "min_cm": 3.0 }
  },
  "Evidence": {
    "guide_page": 12,
    "draft_page": null,
    "draft_locator": { "section": 0, "paragraph": 7, "char": 0 },
    "excerpt": "potongan singkat, maksimum 300 karakter"
  },
  "FindingDraft": {
    "code": "MARGIN_KIRI_MIN",
    "title": "Margin kiri kurang dari 3 cm",
    "description": "…",
    "severity": "penggugur",
    "confidence": "pasti",
    "evidence": { "guide_page": 12, "draft_page": null, "draft_locator": { "section": 0, "paragraph": 7, "char": 0 }, "excerpt": "…" },
    "proposal": { "action": "set_margin", "params": { "side": "left", "cm": 3.0 } }
  }
}
```

Aturan bukti:

- `severity` hanya `penggugur` atau `catatan`.
- `confidence` hanya `pasti`, `perkiraan`, `model`.
- Setiap temuan wajib punya `evidence.guide_page` (bila aturan berasal dari panduan) dan salah satu `draft_page` atau `draft_locator`.
- DOCX tidak menyimpan nomor halaman andal. Untuk DOCX, `draft_page` boleh `null`; `draft_locator` wajib. Untuk PDF, `draft_page` wajib terisi.
- `excerpt` maksimum 300 karakter dan tidak pernah masuk log sistem.

Kode galat alat: `INVALID_INPUT`, `DOCUMENT_NOT_FOUND`, `REFERENCE_NOT_FOUND`, `UNSUPPORTED_FORMAT`, `PARSE_FAILED`, `RULESET_NOT_FOUND`, `UPSTREAM_TIMEOUT`, `UPSTREAM_RATE_LIMITED`, `UPSTREAM_UNAVAILABLE`, `APPROVAL_REQUIRED`, `POLICY_VIOLATION`, `INTERNAL`.

Kode `UNSUPPORTED_FORMAT`, `PARSE_FAILED`, dan `INVALID_INPUT` hanya muncul di dalam amplop alat dan `runs.error_code`; respons HTTP memakai `UNSUPPORTED_MEDIA_TYPE`, `FILE_UNREADABLE`, dan `VALIDATION_ERROR`.

### 6.1 `read_document`

| Atribut | Nilai |
|---|---|
| Tujuan | Mengambil teks dan struktur dari DOCX/PDF |
| Input | `{ "document_id": "uuid" }` |
| Sifat | Deterministik, tanpa jaringan |
| Batas waktu | 30 detik |
| Efek samping | Menyimpan `documents.parsed_json`, `page_count` |

Keluaran:

```json
{
  "document_id": "…",
  "format": "docx",
  "page_count": null,
  "text": { "characters": 41230, "words": 6800 },
  "sections": [
    {
      "index": 0,
      "page_start": 1,
      "paragraphs": [ { "index": 0, "page": 1, "style": "Heading 1", "text": "…" } ]
    }
  ],
  "tables": [ { "index": 0, "rows": 4, "columns": 3, "page": 3 } ],
  "headings": [ { "level": 1, "text": "…", "page": 1 } ],
  "warnings": []
}
```

Catatan:

- DOCX: `page_count` diisi dari properti dokumen bila tersedia; nomor halaman paragraf memakai `w:lastRenderedPageBreak` bila ada, selain itu `null`.
- PDF: `page_count` pasti; setiap paragraf membawa nomor halaman.
- Teks lengkap tidak pernah dikirim ke API publik; `parsed_json` hanya untuk pemrosesan internal.

### 6.2 `measure_format`

| Atribut | Nilai |
|---|---|
| Tujuan | Mengukur margin, huruf, spasi, ukuran halaman, penomoran halaman |
| Input | `{ "document_id": "uuid" }` |
| Sifat | Deterministik, tanpa jaringan |
| Batas waktu | 30 detik |
| Efek samping | Tidak ada (murni membaca) |

Keluaran:

```json
{
  "document_id": "…",
  "format": "docx",
  "overall_confidence": "pasti",
  "page_count": 25,
  "confidence_by_aspect": { "margins": "pasti", "typography": "pasti", "spacing": "pasti", "page_numbers": "perkiraan" },
  "sections": [
    {
      "index": 0,
      "orientation": "portrait",
      "page_size_cm": { "width": 21.0, "height": 29.7 },
      "margins_cm": { "top": 2.54, "right": 2.54, "bottom": 2.54, "left": 2.54 },
      "header_cm": 1.25,
      "footer_cm": 1.25
    }
  ],
  "typography": {
    "default_font": "Times New Roman",
    "default_size_pt": 12,
    "runs": [ { "paragraph_index": 3, "font": "Times New Roman", "size_pt": 12, "bold": false } ]
  },
  "spacing": [ { "section_index": 0, "line_spacing": 1.5, "before_pt": 0, "after_pt": 0 } ],
  "page_numbers": { "present": true, "position": "bottom_center", "format": "arabic" },
  "warnings": []
}
```

Aturan DOCX:

- `overall_confidence` = nilai terendah dari `margins`, `typography`, dan `spacing`; `page_numbers` tidak menurunkannya karena posisi render tidak dapat dipastikan.
- Margin dibaca **per bagian dokumen** dari `w:pgMar` (twip → cm), bukan dirata-ratakan.
- Ukuran halaman dari `w:pgSz`; jenis huruf dari `styles.xml` dan `run`.
- Spasi baris dari `w:spacing` (`line`, `lineRule`, `before`, `after`).
- Bila nilai tidak ditemukan, laporkan `null` dan tambahkan peringatan; jangan menebak.

Aturan PDF:

- Margin diperkirakan dari kotak teks; `confidence_by_aspect` berisi `perkiraan` untuk margin, tipografi, dan spasi.
- `page_count` tetap `pasti`.
- `warnings` wajib memuat anjuran memakai DOCX untuk hasil pasti.

Aturan tambahan implementasi DOCX (aditif, versi 1.0.3):

- `sections[i].typography` menambah `{ "font_name": string|null, "font_size_pt": number|null }`, hasil nilai dominan bagian tersebut. Ini medan aditif; konsumen lama boleh mengabaikannya.
- `typography.runs[j].section_index` menambah indeks bagian asal run. `paragraph_index` tetap indeks paragraf global 0-based sepanjang `w:body`, termasuk paragraf pembawa `w:sectPr`.
- Nilai dominan dihitung dari bobot jumlah karakter teks, bukan jumlah paragraf. Seri dimenangkan nilai yang muncul lebih dulu.
- Pembulatan: sentimeter dan poin dua desimal, kecuali jarak header/footer dan `before_pt`/`after_pt` satu desimal. Konversi twip memakai `1440/2.54` per sentimeter.
- `lineRule` selain `auto` (misalnya `exact`) tidak dapat dinyatakan sebagai kelipatan baris: `line_spacing` dilaporkan `null` disertai peringatan.
- `page_numbers` saat tidak ada field `PAGE`: `{ "present": false, "position": null, "format": null }`. Saat ada: `position` berisi `top_*`/`bottom_*` bila tunggal, `null` bila ganda, dan `format` dipetakan dari `w:pgNumType` (`decimal` menjadi `arabic`).
- `page_count` DOCX dibaca dari `docProps/app.xml` medan `Pages`; bila tidak ada, `null` dan peringatan.
- `overall_confidence` adalah nilai terendah dari `margins`, `typography`, dan `spacing`. `page_numbers` selalu `perkiraan` untuk DOCX dan tidak menurunkan nilai keseluruhan.
- Margin, ukuran halaman, jarak header/footer, dan tipografi yang tidak ditemukan dilaporkan `null` disertai peringatan; alat tidak menebak nilai bawaan Word.
- Spasi baris yang tidak ditulis di mana pun memakai bawaan OOXML satu baris (`240` twip), bukan tebakan.

Aturan tambahan implementasi PDF (aditif, versi 1.0.4):

- `sections[]` dibentuk dari kelompok halaman berurutan yang ukuran halamannya sama. Dokumen satu ukuran menghasilkan satu bagian; dokumen campuran portrait dan landscape menghasilkan beberapa bagian.
- Margin diukur dari kotak teks, bukan dari kotak halaman: `left` dan `top` adalah jarak terkecil teks ke tepi, `right` dan `bottom` adalah jarak terjauh. Baris yang dikenali sebagai nomor halaman tidak diikutkan. Karena baris tidak selalu mencapai margin kanan, `right` cenderung lebih besar dari margin sebenarnya; seluruh aspek tetap `perkiraan`.
- `header_cm` dan `footer_cm` selalu `null` disertai peringatan karena PDF tidak menyimpan jarak header/footer.
- `typography.runs` memuat satu entri per baris teks, dan `paragraph_index` adalah indeks baris 0-based sepanjang dokumen, bukan indeks paragraf. PDF tidak menyimpan struktur paragraf.
- `typography.default_font`, `sections[].typography`, dan `spacing[].line_spacing` dihitung dari baris teks tanpa nomor halaman. Spasi baris adalah median jarak garis dasar dibagi ukuran huruf dominan, dibulatkan dua desimal; bila baris kurang dari tiga, nilainya `null` disertai peringatan.
- `spacing[].before_pt` dan `spacing[].after_pt` selalu `null` disertai peringatan karena jarak antar paragraf tidak dapat dipastikan.
- `page_numbers` dideteksi dari baris yang seluruh isinya berupa nomor, dengan awalan opsional `Halaman`/`hal.`/`page`, di zona atas atau bawah 15 persen halaman. Bila tidak terdeteksi: `{ "present": false, "position": null, "format": null }` disertai peringatan. Bila terdeteksi di beberapa penempatan, `position` bernilai `null` menurut aturan DOCX.
- Nama huruf PDF dipetakan dari nama internal berkas ke nama keluarga untuk keluarga umum (Times New Roman, Arial, Helvetica, Courier New, Calibri, Cambria, Georgia, Verdana, Tahoma, Garamond, Book Antiqua). Nama lain dilaporkan apa adanya disertai peringatan.
- `warnings` selalu memuat anjuran memakai DOCX untuk hasil pasti, dengan urutan tetap: anjuran DOCX, peringatan per bagian (margin lalu spasi), nomor halaman tidak terdeteksi, header/footer, jarak paragraf, lalu nama huruf internal.

### 6.3 `build_checklist`

| Atribut | Nilai |
|---|---|
| Tujuan | Memilih atau membangun pustaka aturan |
| Input | `{ "scheme_code": "", "institution": "…", "year": 2026, "proposal_type": "penelitian", "guide_document_id": "uuid|null", "force_refresh": false }` |
| Sifat | DB + opsional model; tanpa jaringan metadata |
| Batas waktu | 60 detik untuk ekstraksi model |
| Efek samping | Membuat/memperbarui `rulesets`, `rules` |

Keluaran:

```json
{
  "ruleset": {
    "id": "…",
    "scheme_code": "PDP-2026",
    "institution": "…",
    "year": 2026,
    "version": 1,
    "status": "active",
    "extraction_strategy": "cached",
    "cache_hit": true
  },
  "rules": [ "Rule" ],
  "needs_human_review": false,
  "warnings": []
}
```

Urutan strategi:

1. `library` — ruleset aktif sudah ada untuk kombinasi skema/lembaga/tahun dan tidak berasal dari dokumen panduan.
2. `cached` — ruleset tersimpan dari run sebelumnya, termasuk hasil ekstraksi panduan; `cache_hit=true`.
3. `structured` — panduan memuat tabel aturan yang dapat diparsing deterministik.
4. `model` — ekstraksi dengan `ReasoningProvider`; hasil berstatus `draft` dan `needs_human_review: true`.
5. `manual_pending` — tidak ada panduan dan model tidak tersedia; kembalikan `ok:false` dengan `RULESET_NOT_FOUND`.

Aturan cache dan versi:

- Pencarian cache memakai `scheme_code + institution + year + proposal_type`; bila `scheme_code` kosong, filter skema dihilangkan sehingga pencocokan memakai `institution + year + proposal_type` (sejak 1.0.32). Ruleset berstatus `archived` tidak dipakai; versi `active` didahulukan dari `draft`; urutan tie-breaker `version` desc lalu `scheme_code` lalu `id`.
- `cache_hit=true` dan `meta.cached=true` bila ruleset non-arsip ditemukan tanpa `force_refresh`. Panduan tidak dibaca ulang. `warnings` tersimpan ikut dikembalikan.
- `force_refresh=true` mengekstraksi ulang lalu menyimpan `version` tertinggi + 1. Versi lama diarsipkan hanya bila hasil baru langsung `active`; hasil `model` yang `draft` tidak mengarsipkan pustaka aktif, sehingga pustaka lama tetap dipakai sampai pengganti ditinjau.
- `structured` hanya menerima tabel dengan kolom `Kode`, `Ketentuan`, `Kategori`, `Metode`, `Severity`, dan `Params`. `Params` wajib objek JSON. Baris rusak atau duplikat dilewati dan dilaporkan pada `warnings`, bukan ditebak.
- Bila panduan tidak memuat tabel dan provider tidak tersedia, hasilnya `RULESET_NOT_FOUND`. Bila provider tersedia, hasil `model` disimpan sebagai `draft` dan tidak pernah otomatis menjadi `active`.
- `guide_page` diisi nomor halaman tabel untuk PDF; untuk DOCX boleh `null`.
- Nama ruleset dibentuk `Pustaka Aturan {scheme_code} {year}` karena input alat tidak memuat nama skema; bila `scheme_code` kosong dipakai `Pustaka Aturan Umum {year}`.

**Catatan implementasi 1.0.28.** Graf meneruskan provider ekstraksi aturan (`build_rule_extraction_provider(settings)`) ke `ensure_ruleset` lalu ke `build_checklist`; provider hanya dipakai bila panduan tidak memuat tabel aturan. Setiap aturan hasil model dipaksa `check_method=model` dan `severity=catatan` (nilai dari model diabaikan), tetap berstatus `draft` dengan `needs_human_review=true`. Saat `build_checklist` dijalankan dari graf, event `thought` dikirim sebelum `tool_call`, dan `tool_result` `build_checklist` membawa medan aditif `extraction` bernilai `table`, `model`, atau `fallback`; saat fallback disertai `reason` (`provider_not_configured`, `no_guide`, `model_call_failed`, `no_valid_rules`).

**Catatan implementasi 1.0.33.** Teks panduan prosa diekstrak per bagian maksimal 10.000 karakter pada batas paragraf/baris/spasi, lalu hasilnya digabung berurutan dengan deduplikasi kode. Kegagalan sebagian bagian dicatat sebagai peringatan dan tidak membuang aturan dari bagian lain; bila semua bagian gagal, kode galat tetap `PARSE_FAILED`. Jalur tabel tetap didahulukan dan tidak memanggil model bila aturan tabel valid. Log kegagalan model memuat nama pemanggil (`plan_work`, `build_proposals`, `extract_rules`, `health_check`), kode galat, jumlah percobaan, dan durasi percobaan terakhir tanpa isi prompt/respons atau kredensial. Tidak ada perubahan payload API.

### 6.4 `check_compliance`

| Atribut | Nilai |
|---|---|
| Tujuan | Menguji setiap aturan terhadap pengukuran dan struktur draf |
| Input | `{ "document_id": "uuid", "ruleset_id": "uuid", "measurements": "object|null" }` — bila `measurements` null, alat memanggil `measure_format` internal. |
| Sifat | Deterministik, tanpa jaringan |
| Batas waktu | 20 detik |
| Efek samping | Tidak ada |

Keluaran:

```json
{
  "checked_rules": 24,
  "skipped_rules": [ { "code": "SITASI_IEEE", "reason": "check_method=model" } ],
  "findings": [ "FindingDraft" ]
}
```

Jenis aturan yang didukung deterministik:

| `params.kind` | Pemeriksaan |
|---|---|
| `margin_min` | Margin per sisi ≥ ambang |
| `page_size` | Ukuran halaman = A4 |
| `font_family` | Huruf default/run termasuk daftar diizinkan |
| `font_size` | Ukuran huruf dalam rentang |
| `line_spacing` | Spasi baris dalam rentang |
| `page_limit` | Jumlah halaman ≤ ambang |
| `section_required` | Bagian wajib ada (abstrak, metode, anggaran, lampiran) |
| `page_numbering` | Penomoran halaman ada dan sesuai posisi |
| `title_format` | Judul memenuhi pola |

Aturan teks non-format (kategori `struktur` dan `administratif`) diperiksa bila `blocks` teks draf tersedia; pembungkus alat membaca teks secara otomatis bila ada aturan aktif yang memerlukannya:

| Kode aturan | Pemeriksaan |
|---|---|
| `STRUCTURE_SECTIONS`, `REQUIRED_SECTIONS` | Seluruh nama bagian di `params.sections` muncul di teks draf |
| `CPMK_PRESENT` | Jumlah blok yang memuat `params.keyword` (default `CPMK`) ≥ `params.min_items` |
| `ASSESSMENT_PRESENT`, `MODULE_PRESENT`, `ADMIN_PARTNER_LETTER`, `ADMIN_CONSENT` | Salah satu kata kunci di `params.keywords` muncul di teks draf |

Tanpa teks draf, aturan teks dicatat di `skipped_rules` dengan alasan `"teks dokumen tidak tersedia"`; aturan kategori `angka` dan `sitasi` tetap dilewati di alat ini karena ditangani `check_numbers` dan `crosscheck_citations`. Aturan dengan `check_method=model` dilewati deterministik dan dicatat di `skipped_rules`; agen dapat memprosesnya terpisah.

### 6.5 `crosscheck_citations`

| Atribut | Nilai |
|---|---|
| Tujuan | Lintas-cek dua arah antara kutipan badan teks dan daftar pustaka |
| Input | `{ "document_id": "uuid", "style": "apa|ieee|auto", "citation_required": true }` — `citation_required` opsional (aditif 1.0.34), default `true` |
| Sifat | Deterministik, tanpa jaringan |
| Batas waktu | 20 detik |
| Efek samping | Tidak ada; entri pustaka disimpan agen ke `references` |

Keluaran:

```json
{
  "style": "apa",
  "citations": [ { "index": 0, "raw": "(Santoso, 2021)", "normalized": "santoso 2021", "page": 4, "paragraph_index": 31 } ],
  "bibliography": [ { "index": 0, "raw": "Santoso, B. (2021). …", "authors": [ "Santoso" ], "year": 2021, "title": "…", "doi": null } ],
  "matched": [ { "citation_index": 5, "reference_index": 0, "score": 97 } ],
  "unmatched_citations": [ { "index": 11, "raw": "(Pratama, 2019)", "page": 6, "paragraph_index": 44 } ],
  "uncited_references": [ { "reference_index": 3, "raw": "…" } ]
}
```

- Gaya `apa`: pola `(Nama, Tahun)` dan `Nama (Tahun)`. Satu kelompok tanda kurung dapat memuat beberapa kutipan yang dipisah `;`.
- Gaya `ieee`: pola `[n]` dan `[n, m]`; rentang `[2-4]` diperluas menjadi setiap nomor. Satu nomor menghasilkan satu entri `citations`.
- Gaya `auto`: hitung kemunculan kutipan APA dan nomor IEEE di badan; IEEE dipilih hanya bila jumlah nomor lebih banyak, selain itu APA. Seri dimenangkan APA.
- Bagian pustaka dimulai dari heading `Daftar Pustaka`, `Daftar Rujukan`, `Referensi`, `Reference(s)`, atau `Bibliography` (peka huruf besar/kecil, boleh berakhiran `:`). Tanpa heading, `bibliography` kosong dan seluruh kutipan menjadi `unmatched_citations`.
- Hanya blok sebelum heading yang dipindai sebagai kutipan. Setiap blok setelah heading dianggap satu entri pustaka.
- Pencocokan APA memakai `rapidfuzz` `token_set_ratio` pada bentuk ternormalisasi `nama-keluarga-pertama tahun` (huruf kecil). Ambang `90`, inklusif. Tahun kutipan dan tahun rujukan wajib sama; skor hanya membandingkan nama. Bila beberapa rujukan memiliki skor sama, indeks rujukan terkecil dipilih.
- Pencocokan IEEE memakai label `[n]` pada awal entri pustaka dan bernilai `100` tanpa fuzzy. Nomor tanpa entri menjadi `unmatched_citations`; entri tanpa nomor menjadi `uncited_references`.
- `citations[].index` dan `bibliography[].index` 0-based menurut urutan kemunculan. `matched[].score` bilangan bulat 0–100.
- Pada DOCX, `page` bernilai `null` dan `paragraph_index` adalah indeks paragraf badan 0-based. Pada PDF, `page` adalah nomor halaman 1-based dan `paragraph_index` adalah indeks baris teks 0-based.
- Hasil deterministik: urutan masukan dipertahankan; tanpa nilai acak. Amplop alat menambahkan `document_id` dan `format` (`docx`/`pdf`) secara aditif.
- Bila `citation_required=false` (dipakai untuk jenis `pendidikan`), alat tidak memindai sitasi dan mengembalikan `citations`, `bibliography`, `matched`, `unmatched_citations`, `uncited_references` kosong dengan medan aditif `skipped: true`. Nilai `citation_required` selain boolean ditolak `INVALID_INPUT`.

### 6.6 `check_numbers`

| Atribut | Nilai |
|---|---|
| Tujuan | Memeriksa konsistensi anggaran, durasi, jumlah anggota, dan judul |
| Input | `{ "document_id": "uuid", "ruleset_id": "uuid", "proposal_type": "penelitian|pengabdian|pendidikan|null" }` — `proposal_type` opsional (aditif 1.0.34) |
| Sifat | Deterministik, tanpa jaringan |
| Batas waktu | 20 detik |
| Efek samping | Tidak ada |

Keluaran:

```json
{
  "extracted": {
    "budget_total": 48500000,
    "budget_itemized_total": 48500000,
    "budget_ceiling": 50000000,
    "duration_months": 10,
    "duration_limit_months": 12,
    "member_count": 3,
    "member_min": 2,
    "member_max": 4,
    "titles": { "cover": "…", "abstract": "…", "attachment": "…" }
  },
  "mismatches": [],
  "findings": []
}
```

- Batas diambil dari aturan ruleset aktif: `MAX_BUDGET` (`params.max_idr` atau `max`), `DURATION_MONTHS` (`params.months`), `MAX_TEAM_MEMBERS` (`params.max_members` atau `max`), dan `MIN_TEAM_MEMBERS` (`params.min_members` atau `min`) bila ada. Kode lain diabaikan.
- `limits_from_rules(rules, proposal_type)` dapat menerima penimpaan batas per jenis lewat `params.by_proposal_type[<jenis>]` (mis. `MAX_BUDGET.params.by_proposal_type.pendidikan.max_idr`); tanpa penimpaan, nilai umum dipakai. `check_numbers` meneruskan `proposal_type` proyek dari node deterministik.
- Angka rupiah diparse dari pola `Rp`, titik ribuan, koma desimal, dan kata "juta"/"miliar". Contoh: `Rp50.000.000`, `Rp 50.000.000,00`, `Rp50 juta`, `Rp1,5 juta`.
- `budget_total` adalah total yang diklaim (paragraf memuat "total anggaran", "anggaran yang diajukan", atau "total usulan"). `budget_itemized_total` adalah jumlah baris rincian bernomor format `Label: Rp…`. Medan `budget_itemized_total` bersifat aditif.
- `duration_months` adalah kemunculan durasi pertama; seluruh kemunculan `n bulan`/`n bln` dibandingkan. Durasi berbeda antarbagian menjadi `DURATION_INCONSISTENT`; nilai terpanjang di atas `duration_limit_months` menjadi `DURATION_OVER_LIMIT`. Aturan yang menuntut durasi tepat harus dinyatakan sebagai aturan terpisah, bukan ditebak dari `duration_limit_months`.
- `member_count` dibaca dari pola "tim terdiri atas n orang", "jumlah anggota tim n orang", atau "anggota tim sebanyak n orang". Nilai di luar rentang `member_min`–`member_max` menjadi `MEMBER_COUNT_OUT_OF_RANGE`.
- Judul dikenali dari label eksplisit: `Judul:` (sampul), `Judul Penelitian:` (abstrak), dan `Judul Usulan:`/`Judul Lampiran:` (lampiran). Bila label sampul tidak ada, paragraf pertama non-kosong dipakai sebagai sampul. Perbandingan memakai `rapidfuzz` `token_set_ratio` setelah huruf kecil dan tanda baca dinormalkan.
- Selisih judul di bawah ambang `85` menjadi `catatan`, bukan `penggugur`. Hanya pasangan terburuk yang dilaporkan agar satu masalah tidak berulang.
- Setiap `mismatches[]` memuat `code`, `field`, `expected`, `actual`, `severity`, dan `paragraph_index`.
- Setiap `findings[]` memakai bentuk `FindingDraft` dengan `confidence: pasti`. `evidence.guide_page` diisi halaman aturan terkait; untuk `TITLE_MISMATCH` nilainya `null` karena tidak berasal dari tabel aturan. DOCX memakai `draft_page: null` dan `draft_locator`; PDF memakai nomor halaman.
- Nilai yang tidak ditemukan dilaporkan `null` dan tidak menghasilkan temuan.

### 6.7 `query_crossref`

| Atribut | Nilai |
|---|---|
| Tujuan | Verifikasi metadata dan status penarikan |
| Input | `{ "mode": "doi|search", "doi": "…|null", "title": "…|null", "authors": "…|null", "year": 2021, "limit": 5, "force_refresh": false }` |
| Sifat | Jaringan |
| Batas waktu | 8 detik per percobaan |
| Coba ulang | 2 kali untuk 429/5xx, backoff 1 dtk lalu 3 dtk + jitter |
| Cache | 7 hari per kueri ternormalisasi; `force_refresh=true` melewati cache (dipakai pemantauan) |
| Antrean | Terpisah: DOI (konkurensi 2) dan pencarian (konkurensi 1) |
| Header | `User-Agent` memuat `CROSSREF_MAILTO` |

Keluaran:

```json
{
  "source": "crossref",
  "found": true,
  "candidates": [
    {
      "doi": "10.1234/contoh.2021",
      "title": "…",
      "authors": [ "Santoso, B." ],
      "year": 2021,
      "journal": "Jurnal Contoh",
      "publisher": "…",
      "type": "journal-article"
    }
  ],
  "retraction": {
    "is_retracted": false,
    "notice_doi": null,
    "updated_by": [],
    "update_to": [],
    "checked_at": "2026-12-12T08:30:00Z"
  },
  "meta": { "http_status": 200, "latency_ms": 340, "cached": false, "retry_after": null }
}
```

Deteksi penarikan:

- Periksa `update-to` dengan `type = "retraction"` dan `updated-by`/`update-to` terkait.
- Bila ada penanda penarikan, `is_retracted: true`; `retraction_note` diisi teks penerbit.
- Artikel ditarik **tidak** diperlakukan sebagai tidak ditemukan.

### 6.8 `query_openalex`

| Atribut | Nilai |
|---|---|
| Tujuan | Sumber kedua, termasuk status penarikan |
| Input | `{ "doi": "…|null", "title": "…|null", "year": 2021, "limit": 5 }` |
| Sifat | Jaringan |
| Batas waktu | 8 detik |
| Coba ulang | 2 kali, backoff 1 dtk/3 dtk |
| Cache | 7 hari |
| Header | `mailto=OPENALEX_MAILTO` |

Keluaran:

```json
{
  "source": "openalex",
  "found": true,
  "candidates": [
    { "openalex_id": "W…", "doi": "…", "title": "…", "authors": [ "…" ], "year": 2021, "venue": "…", "type": "article", "is_retracted": false, "updated_date": "2026-01-01" }
  ],
  "meta": { "http_status": 200, "latency_ms": 280, "cached": false }
}
```

#### Batas laju

Crossref membedakan batas laju antara kueri tunggal per DOI dan pencarian bibliografis. Klien memakai antrean terpisah: DOI konkurensi 2, pencarian konkurensi 1, serta header `User-Agent` dengan `CROSSREF_MAILTO`. OpenAlex mengirim `mailto=OPENALEX_MAILTO` dan kunci API opsional. Kedua klien mencoba ulang 429/5xx (backoff 1 detik lalu 3 detik + jitter), menghormati `Retry-After`, dan berhenti mencoba ulang bila anggaran harian habis (`stop_on_daily_budget`). Cache simpan hasil 7 hari per kueri ternormalisasi; `force_refresh=true` melewati cache (dipakai pemantauan pascapengajuan). DOI yang tidak ditemukan tidak di-cache agar pendaftaran baru tidak tersembunyi selama 7 hari.

#### Meda penarikan (`updated-by` / `update-to`)

Periksa `update-to` dengan `type = "retraction"` dan `updated-by`/`update-to` terkait. Bila ada penanda penarikan, `is_retracted: true` dan `notice_doi` diisi. Artikel ditarik **tidak** diperlakukan sebagai tidak ditemukan.

### 6.9 `query_doaj`

| Atribut | Nilai |
|---|---|
| Tujuan | Sumber ketiga, khususnya jurnal akses terbuka Indonesia |
| Input | `{ "doi": "…|null", "title": "…|null", "year": 2021, "limit": 5 }` |
| Sifat | Jaringan |
| Batas waktu | 10 detik |
| Coba ulang | 2 kali |
| Cache | 7 hari |

Keluaran:

```json
{
  "source": "doaj",
  "found": true,
  "candidates": [ { "doaj_id": "…", "doi": "…", "title": "…", "authors": [ "…" ], "year": 2021, "journal": "…", "license": "CC BY" } ],
  "meta": { "http_status": 200, "latency_ms": 410, "cached": false }
}
```

Kueri DOAJ: `doi:<doi>` bila DOI ada, selain itu `bibjson.title:"<judul>"`; tahun ditambahkan sebagai `bibjson.year:<tahun>` dengan ` AND `. DOI dinormalisasi (tanpa `https://doi.org/` dan huruf kecil).

#### Rantai verifikasi `verify_references`

1. Urutan sumber: Crossref → OpenAlex → DOAJ. Sumber dilewati bila medan kuncinya kosong.
2. Sumber yang tidak menemukan menghasilkan percobaan `found: false` dan rantai lanjut. Galat layanan dicatat sebagai `error_code` lalu rantai lanjut; satu sumber gagal tidak menghentikan pemeriksaan.
3. Kandidat pertama yang lolos seluruh ambang §5.8 menjadi `verified` dan rantai berhenti.
4. Bila referensi memakai DOI dan kandidat ditemukan tetapi tidak lolos ambang, status menjadi `review` dan rantai berhenti: identitas tidak cocok, bukan alasan mencari sumber lain.
5. Bila referensi hanya memakai judul, kandidat yang tidak lolos ambang tidak menghentikan rantai; sumber berikutnya dicoba dan hasil terburuk tetap `review`.
6. Artikel bertanda penarikan menjadi `problem` dengan `retraction_note`; bukan `verified`.
7. Bila semua sumber tidak menemukan, status `review`. Tidak ada kata "palsu".

Setiap percobaan disimpan berurutan pada `verification_attempts` dan dapat dibaca lewat `GET /references/{reference_id}/attempts`. Kueri percobaan berisi DOI ternormalisasi atau judul yang dikirim.

### 6.10 `find_replacement`

| Atribut | Nilai |
|---|---|
| Tujuan | Mencari artikel pengganti yang **sudah terverifikasi ada** |
| Input | `{ "reference_id": "uuid", "reason": "not_found|retracted", "limit": 5 }` |
| Sifat | Jaringan |
| Batas waktu | 20 detik total |
| Coba ulang | Mengikuti alat sumber |
| Efek samping | Tidak menulis referensi; hanya usulan |

Keluaran:

```json
{
  "candidates": [
    { "source": "crossref", "doi": "…", "title": "…", "authors": [ "…" ], "year": 2022, "journal": "…", "reason": "topik serupa", "metadata_match_score": 88 }
  ],
  "searched_sources": [ "crossref", "openalex" ],
  "none_found": false
}
```

- Hanya kandidat yang ditemukan pada minimal satu sumber.
- Tidak pernah mengarang sitasi dan tidak menulis teks artikel pihak lain.
- Bila `none_found: true`, frontend menampilkan saran manual, bukan tautan palsu.

**Catatan implementasi 1.0.27.** `limit` default 5, rentang 1–20. `reason` hanya `not_found` atau `retracted`. Pencarian memakai Crossref (`mode=search`) dan OpenAlex (kueri judul) dalam batas 20 detik total; kegagalan satu sumber ditoleransi selama sumber lain menjawab. Kandidat ditarik, duplikat (DOI sama atau judul sama), dan artikel asal (DOI sama) dibuang. `metadata_match_score` 0–100 dari rapidfuzz (judul 70, penulis 10, jurnal 10, tahun 10). `REFERENCE_NOT_FOUND` dikembalikan bila `reference_id` tidak ada. Node `find_replacement` hanya berjalan untuk referensi berstatus `problem`; tanpa target atau tanpa klien metadata, langkah rencana ditandai `skipped` dengan event `tool_result` jujur. Hasil disimpan pada `references.replacement` tanpa mengubah referensi; alat ini hanya mengusulkan.

### 6.11 `write_revision`

| Atribut | Nilai |
|---|---|
| Tujuan | Menulis berkas versi baru dari keputusan Peninjauan Hasil |
| Input | `{ "run_id": "uuid", "document_id": "uuid", "dry_run": false }` |
| Sifat | Deterministik, menulis berkas |
| Batas waktu | 30 detik |
| Efek samping | Dokumen baru + baris `revisions` |
| Prasyarat | Peninjauan Hasil lengkap: setiap temuan yang diubah punya `approvals` gate 1 (Peninjauan Hasil) dengan keputusan `accept`/`edit`; pelaku adalah pemilik |

Keluaran:

```json
{
  "revision_id": "…",
  "output_document_id": "…",
  "output_filename": "proposal_v3.docx",
  "diff": [
    { "finding_id": "…", "element": "margin_kiri", "locator": { "section": 0 }, "before": "2,54 cm", "after": "3,00 cm" }
  ],
  "warnings": [],
  "original_untouched": true
}
```

Aksi yang diizinkan:

| `action` | Parameter | Batas |
|---|---|---|
| `set_margin` | `{ "side": "top|right|bottom|left", "cm": 3.0 }` | 0–10 cm |
| `set_font_family` | `{ "family": "Times New Roman" }` | Daftar huruf dari aturan |
| `set_font_size` | `{ "pt": 12 }` | 6–24 pt |
| `set_line_spacing` | `{ "value": 1.5 }` | 1.0–3.0 |
| `normalize_citation_style` | `{ "style": "apa|ieee" }` | Hanya penyeragaman tanda, bukan penulisan ulang isi |

- Perubahan di luar daftar menghasilkan `POLICY_VIOLATION`.
- Nama berkas keluaran selalu baru; berkas asli tidak pernah ditimpa.
- Label versi keluaran = nomor draf berikutnya (`v2` → `v3`); bila draf tidak berlabel, pakai `v{n+1}`.
- Bila `dry_run: true`, tidak menulis berkas; hanya mengembalikan `diff`.
- `write_revision` tidak boleh dipanggil sebelum Peninjauan Hasil lengkap (`final_approval_complete`).

**Catatan implementasi 4.1.** Urutan sumber dokumen: `document_id` masukan, lalu `runs.base_document_id` yang direkam saat run dimulai, lalu draf terbaru proyek. Berkas dasar wajib DOCX; PDF ditolak `UNSUPPORTED_FORMAT` dengan arahan memperbaiki DOCX lalu mengunggah ulang. Empat aksi format (`set_margin`, `set_font_family`, `set_font_size`, `set_line_spacing`) diterapkan ke dokumen baru. `normalize_citation_style` belum dijalankan otomatis dan dicatat sebagai peringatan manual; temuan tanpa proposal otomatis juga menjadi peringatan. Satu revisi per run bersifat idempoten: panggilan ulang mengembalikan revisi yang sama tanpa menulis berkas baru. `dry_run: true` mengembalikan `revision_id`, `output_document_id`, dan `output_filename` bernilai `null` tanpa menulis berkas atau baris basis data. Respons memuat medan aditif `skipped_count`, `warnings_count`, `base_document_id`, dan `version_label`. SHA-256 berkas asli diperiksa sebelum dan sesudah penulisan; berkas keluaran memakai kunci penyimpanan baru dan nama `proposal_v{n}.docx`. Audit `revision.written` dan event alat hanya memuat ID, angka, dan status, tanpa teks proposal.

### 6.12 `send_package`

| Atribut | Nilai |
|---|---|
| Tujuan | Mengirim paket final ke kotak uji tim |
| Input | `{ "run_id": "uuid", "recipient": "test" }` — `recipient` adalah penanda simbolis, bukan alamat surel; server memetakan ke allowlist. |
| Sifat | Jaringan + efek eksternal |
| Batas waktu | 15 detik |
| Coba ulang | 2 kali hanya untuk galat sementara; idempotensi wajib |
| Prasyarat | Peninjauan Hasil lengkap oleh pemilik; hash paket sesuai artifact |

Keluaran:

```json
{
  "artifact_id": "…",
  "artifact_kind": "package_zip",
  "package_sha256": "…",
  "email": { "provider": "…", "to": "kotak-uji@telisik.example", "sent_at": "…", "provider_message_id": "…" }
}
```

- Penerima dibatasi allowlist `EMAIL_TEST_RECIPIENTS`; nilai lain ditolak `POLICY_VIOLATION`. Penanda `"test"` dipetakan ke alamat pertama allowlist.
- Paket memuat: proposal versi baru, diff ringkas, laporan kepatuhan ber-tanggal, dan penafian.
- Tanpa Peninjauan Hasil lengkap, kembalikan `APPROVAL_REQUIRED`.
- Bila hash paket berubah dari artifact, tolak dengan `POLICY_VIOLATION`.

**Catatan implementasi.** Setelah keputusan Peninjauan Hasil lengkap, node `execute_revisions` menulis revisi dan paket ZIP dibangun sebagai artifact. Node `package_and_send` memanggil `send_package`; alat memeriksa ulang SHA-256 berkas paket terhadap artifact, dan bila berubah atau hilang pengiriman ditolak `POLICY_VIOLATION`. Kegagalan kirim ditandai `failed` agar dapat diulang lewat `POST /runs/{run_id}/send`.

### 6.13 Penjadwal pemantauan (di luar 12 kanonik)

Nama internal: `schedule_monitoring`. Bukan alat kanonik dan tidak dihitung dalam dua belas.

| Atribut | Nilai |
|---|---|
| Input | `{ "project_id": "uuid", "reference_ids": ["uuid"], "interval_hours": 6 }` |
| Sifat | DB + penjadwalan |
| Efek samping | Membuat/memperbarui `monitoring_jobs` |
| Prasyarat | Peninjauan Hasil lengkap dan paket terkirim (pemantauan hanya untuk proyek `submitted`) |

Job berjalan setiap 6 jam, memanggil `query_crossref` dengan `force_refresh=true` untuk referensi berstatus `verified`, dan membuat `monitoring_alerts` bila menemukan penarikan. Pemantauan bersifat baca-saja; tidak memerlukan persetujuan tambahan. Proyek `submitted` tetap menyimpan data selama jendela retensi 7 hari dan pemantauan berjalan di dalam jendela itu; setelah proyek dihapus, job berhenti dan data pemantauan ikut terhapus.

**Catatan implementasi 4.5.** Job dijadwalkan otomatis pada node `package_and_send` setelah audit `package.sent`, hanya untuk referensi `verified` milik proyek; proyek ikut berpindah ke `submitted` sesuai §5.14. Setiap job menyimpan `next_run_at = last_run + interval`. Putaran mengambil job yang `next_run_at <= sekarang`; endpoint `run-now` menjalankan seluruh job aktif satu proyek tanpa menunggu jadwal. Hasil Crossref diterapkan: penarikan menjadi `status=problem` + `retraction_note` dan alert `retraction`, kecocokan metadata penuh mempertahankan/memulihkan `verified`, sumber yang gagal membuat alert `source_unavailable` sekali dan tidak mengubah status referensi, dan referensi tanpa DOI atau di luar jendela retensi menonaktifkan job. Putaran latar hanya hidup bila `MONITORING_ENABLED=true`; tanpa itu demo memakai `run-now`.

---

## 7. State Agen dan Graf LangGraph

### 7.1 State

State minimal (wajib, sesuai `AGENTS.md` §3):

| Medan | Tipe | Isi |
|---|---|---|
| `project_id` | UUID | Proyek aktif |
| `goal` | string | Tujuan bahasa alami dari pengguna |
| `ruleset_id` | UUID | null | Pustaka aturan terpilih |
| `proposal_type` | string | `penelitian` | `pengabdian` | `pendidikan` | Jenis proposal; menentukan ruleset & alat aktif |
| `draft_format` | `docx` \| `pdf` | Format draf |
| `rules` | list[Rule] | Aturan yang dipakai |
| `measurements` | object | Hasil `measure_format` |
| `findings` | list[FindingDraft] | Temuan |
| `references` | list[Reference] | Entri pustaka dan statusnya |
| `plan` | list[PlanStep] | Rencana kerja yang ditampilkan |
| `proposals` | list[Proposal] | Usulan perbaikan per temuan |
| `approvals` | list[Approval] | Keputusan Peninjauan Hasil (otomatis atas nama pemilik atau manual untuk run warisan) |
| `artifacts` | list[Artifact] | Berkas keluaran |
| `audit` | list[AuditEntry] | Jejak langkah |

Medan operasional tambahan: `run_id`, `document_ids` (`guide`, `draft`), `status`, `error`, `monitor_refs`.

**Catatan implementasi 1.0.29.** `AgentState` di `backend/app/agent/state/__init__.py` adalah sumber kebenaran state minimal. `AgentGraphState` di `backend/app/agent/graph.py` adalah subset operasional graf LangGraph yang memuat `goal` dan medan yang dipakai node.

**Catatan implementasi 1.0.34.** `AgentGraphState` dan `load_context` memuat `proposal_type` dari proyek. Untuk jenis `pendidikan`, node deterministik melewati `crosscheck_citations` (langkah rencana ditandai `skipped`) dan node verifikasi referensi menandai langkah `query_crossref`/`query_openalex`/`query_doaj` `skipped` tanpa memanggil sumber metadata. Alat tetap tersedia; perilaku ini mengikuti §5.4/§9.1 bahwa sitasi opsional bagi Pendidikan.

`PlanStep`: `{ "step": 1, "action": "measure_format", "label": "Mengukur format draf", "status": "pending|running|done|skipped", "reason": "alasan langkah dari model (opsional, kosong untuk fallback)" }`.

**Catatan implementasi 1.0.37.** Rencana kerja kanonik berisi 15 langkah berurutan: `read_document`, `measure_format`, `build_checklist`, `check_compliance`, `crosscheck_citations`, `check_numbers`, `query_crossref`, `query_openalex`, `query_doaj`, `triage_and_score`, `find_replacement`, `build_proposals`, `final_approval`, `write_revision`, `send_package`. `plan_work` selalu memakai daftar kanonik itu; model hanya boleh mengisi `label` dan `reason` untuk action yang dikenal, sedangkan action asing, tidak kanonik, atau duplikat dicatat sebagai `dropped` pada log tanpa mengubah daftar. Worker dan node graf menandai setiap langkah nyata yang dijalankan (`done`), melewati langkah tanpa pustaka/aturan yang relevan (`skipped`), dan menutup sisa langkah `pending`/`running` menjadi `done` setelah run `completed`. Langkah Peninjauan Hasil (`final_approval`) ditandai `done` pada run otomatis, bukan `running`/"Menunggu Anda".

### 7.2 Graf

```mermaid
flowchart TD
  A[load_context] --> B[plan_work]
  B --> C{ruleset tersimpan?}
  C -- ya --> E[read_and_measure]
  C -- tidak --> D[ensure_ruleset] --> E
  E --> F{format draf?}
  F -- docx --> G[ukur pasti]
  F -- pdf --> H[ukur perkiraan + label]
  G --> I[run_deterministic_checks]
  H --> I
  I --> J{ada referensi?}
  J -- tidak --> L[triage_and_score]
  J -- ya --> K[verify_references: crossref → openalex → doaj]
  K --> L
  L --> M{ada penggugur?}
  M -- ya --> N[find_replacement]
  M -- tidak --> O[build_proposals]
  N --> O
  O --> P[final_approval otomatis]
  P --> Q[execute_revisions]
  Q --> S[package_and_send]
```

### 7.3 Node

| Node | Tanggung jawab | Alat |
|---|---|---|
| `load_context` | Memuat proyek, dokumen, persetujuan data | — |
| `plan_work` | Menyusun `plan` kanonik 15 langkah berbasis `goal` (sumber `runs.goal` → `projects.goal` → default netral); model hanya mengisi label/alasan; fallback deterministik dengan alasan terlihat | `ReasoningProvider` |
| `ensure_ruleset` | Memilih/membangun ruleset; ekstraksi model bila panduan tanpa tabel | `build_checklist` |
| `read_and_measure` | Membaca dan mengukur dokumen | `read_document`, `measure_format` |
| `run_deterministic_checks` | Kepatuhan, sitasi, angka | `check_compliance`, `crosscheck_citations`, `check_numbers` |
| `verify_references` | Rantai fallback tiga sumber + kecocokan + retraksi | `query_crossref`, `query_openalex`, `query_doaj` |
| `triage_and_score` | Pisahkan penggugur/catatan, hitung skor lewat `triage_run` | — |
| `find_replacement` | Cari pengganti hanya bila ada penggugur terkait | `find_replacement` |
| `build_proposals` | Susun usulan perbaikan | `ReasoningProvider` opsional |
| `final_approval` | Memutuskan temuan otomatis atas nama pemilik dengan audit `auto`; tanpa `interrupt` atau event `gate` pada alur baru | — |
| `execute_revisions` | Tulis berkas baru | `write_revision` |
| `package_and_send` | Paket + surel | `send_package` |

### 7.4 Percabangan adaptif

| Kondisi | Percabangan | Bukti di state/event |
|---|---|---|
| Ruleset sudah ada | Lewati ekstraksi panduan | `plan` menandai langkah `skipped`; `build_checklist.cache_hit=true` |
| Draf DOCX | Pengukuran pasti | `confidence_by_aspect` = `pasti` |
| Draf PDF | Pengukuran perkiraan | `confidence_by_aspect` = `perkiraan`, `warnings` |
| Crossref tidak menemukan | Lanjut OpenAlex, lalu DOAJ | `verification_attempts` berurutan |
| Tidak ada penggugur | Lewati `find_replacement` | `plan` menandai `skipped` |
| Tidak ada temuan | Node `final_approval` otomatis mencatat audit `final_approval_skipped_no_findings` lalu melanjutkan agen (endpoint manual `decisions: []` tetap ada untuk run warisan) | audit `final_approval_skipped_no_findings`; tanpa baris `approvals` |

Percabangan `find_replacement` ditegakkan di dalam node: bila proyek tidak memiliki referensi `problem`, langkah ditandai `skipped` dan event `tool_result` mencatat alasan tanpa memanggil jaringan.

### 7.5 Checkpointer dan resume

- `thread_id` = `run_id`.
- Checkpointer graf memakai `InMemorySaver` di uji/SQLite dan `AsyncPostgresSaver` saat `DATABASE_URL` PostgreSQL (lihat catatan implementasi di bawah).
- Tabel domain `runs`, `findings`, `references`, `approvals` adalah sumber kebenaran state dan keputusan. API tidak bergantung pada tabel internal checkpointer.
- Alur baru menjalankan graf sampai `END` tanpa jeda. Resume setelah Peninjauan Hasil manual hanya berlaku untuk run warisan: endpoint menyimpan keputusan dan mengubah status run, lalu graf melanjutkan dari `run_id`; node `final_approval` versi baru tidak memanggil `interrupt()`.

Status implementasi 4.2/Sprint A: saat aplikasi berjalan dengan `DATABASE_URL` PostgreSQL, lifespan membuka `AsyncPostgresSaver` (URL `postgresql+asyncpg://` dikonversi menjadi `postgresql://`), menjalankan `setup()`, dan merakit ulang graf dengan saver tersebut sehingga jeda run warisan bertahan lintas proses deployment. Uji dan SQLite tetap memakai `InMemorySaver`. Keputusan dan status run tetap di tabel domain.

**Catatan implementasi 1.0.37.** Worker dan node graf (`triage_and_score`, `final_approval`, `build_proposals`, `execute_revisions`, `package_and_send`) menandai langkah kanonik masing-masing lewat helper rencana bersama dan menyiarkan event `plan` berisi rencana lengkap. Langkah `query_crossref`, `query_openalex`, dan `query_doaj` ditandai `done` bila sumber ditanya dan `skipped` bila proyek tidak memiliki pustaka atau verifikasi tidak berlaku. Panel diff revisi di layar Persetujuan memilih revisi berdasarkan `run_id` run aktif, tidak jatuh ke revisi run lain, dan tombol "Unduh Berkas Revisi" hanya tampil bila ada perubahan nyata yang diterapkan pada dokumen keluaran.

**Catatan implementasi 1.0.35.** Worker `WORKER_ENABLED=true` menjalankan run sampai status terminal `completed` atau `failed`: tidak ada perubahan ke `awaiting_approval`, event `gate`, atau pesan menunggu. Fase akhir menandai `build_proposals` selesai dan `final_approval` berjalan, memancarkan status `running` `"Pemeriksaan selesai; menyusun usulan perbaikan."`, lalu memanggil graf sampai `END`. Setelah run `completed`, langkah rencana `pending`/`running` ditutup generik menjadi `done` tanpa mengubah langkah `skipped`, dan event `plan` final disiarkan agar progres 100%. Galat graf yang meninggalkan run nonterminal diteruskan agar `process_run` mencatat `failed` dengan kode kontrak. Triase tidak lagi memindahkan run ke `awaiting_approval` atau memancarkan event `plan`/`gate`. Variabel lingkungan worker tetap: `OPENALEX_MAILTO`, `OPENALEX_API_KEY`, `WORKER_ENABLED`, `WORKER_POLL_SECONDS`.

**Catatan implementasi Sprint A (22 Des 2026; historis, diganti 1.0.35).** Bawaan `WORKER_ENABLED=false`: endpoint run menjadwalkan graf LangGraph 11 tahap sebagai eksekutor tunggal. Bila `WORKER_ENABLED=true`, worker antrean opsional di `backend/app/services/job_worker.py` berjalan di lifespan (`WORKER_POLL_SECONDS=2`) dan endpoint tidak menjadwalkan graf bersamaan untuk menghindari pemrosesan ganda; worker mengambil run `queued` paling lama, mengklaimnya menjadi `running`, lalu menjalankan urutan `ensure_ruleset` (memakai ruleset tersimpan atau `build_checklist`; `skipped` bila `cache_hit`), `read_and_measure` (`read_document` + `measure_format`), `run_deterministic_checks` (`check_compliance`, `crosscheck_citations`, `check_numbers`), `verify_references` (rantai Crossref -> OpenAlex -> DOAJ, satu referensi gagal tetap `review`), `triage_and_score` (`persist_triage_scores`), `find_replacement` (hanya untuk artikel ditarik; selain itu `skipped`), `build_proposals`, lalu menjeda di `final_approval` dengan status `awaiting_approval` dan event `gate {gate:1}`. Worker tidak pernah membuat baris `approvals`, revisi, atau artifact. Kegagalan consent, draf hilang, ruleset hilang, atau galat internal menandai run `failed` dengan `error_code` kontrak (`POLICY_VIOLATION`, `DOCUMENT_NOT_FOUND`, `RULESET_NOT_FOUND`, `INTERNAL`), event `error` + `status`, dan audit `run.failed`. Variabel lingkungan baru: `OPENALEX_MAILTO`, `OPENALEX_API_KEY`, `WORKER_ENABLED`, `WORKER_POLL_SECONDS`.

---

## 8. Semantik Peninjauan Hasil

### 8.1 Invarian

1. Tidak ada penulisan permanen atau pengiriman paket sebelum keputusan Peninjauan Hasil lengkap tercatat, atau sebelum audit `final_approval_skipped_no_findings` dicatat untuk run tanpa temuan.
2. `write_revision` menolak dengan `APPROVAL_REQUIRED` bila Peninjauan Hasil belum lengkap.
3. `send_package` menolak dengan `APPROVAL_REQUIRED` bila Peninjauan Hasil belum lengkap dan menolak `POLICY_VIOLATION` bila hash paket berubah dari artifact.
4. Keputusan manual hanya oleh pemilik proyek (`owner_id`) dengan peran `peneliti`; keputusan otomatis dicatat atas nama pemilik yang sama dengan metadata audit `auto: true`. Tidak ada peninjau dan tidak ada Gerbang 2.
5. Agen membuat baris `approvals` hanya melalui layanan keputusan otomatis pada alur baru, atas nama pemilik dengan catatan `Diputuskan otomatis oleh sistem.` dan audit `auto: true`; endpoint manual tetap tersedia untuk run warisan.
6. Setiap keputusan menulis `audit_log` dalam transaksi yang sama.
7. Keputusan bersifat final; perubahan memerlukan run baru.
8. Run tanpa temuan, baik otomatis maupun manual, hanya dilewati setelah audit `final_approval_skipped_no_findings` tercatat dan tidak ada baris `approvals` yang dibuat.

### 8.2 Peninjauan Hasil

- **Alur baru (1.0.35).** Node `final_approval` memanggil layanan keputusan otomatis. Semua temuan `open` diterima otomatis (`accepted` + `Approval` `accept`); temuan warisan tidak konsisten dilengkapi atau dinormalkan agar keputusan lengkap. Bila tidak ada temuan, audit `final_approval_skipped_no_findings` dicatat. Alur tidak memakai `interrupt`, tidak menghasilkan event `gate`, dan tidak berhenti di `awaiting_approval`; status run tetap `running` sampai `completed` atau `failed`.
- **Run warisan.** Payload interrupt (bila ada) memuat seluruh temuan `open` + pratinjau revisi; endpoint `POST /runs/{id}/final-approval` tetap menerima keputusan manual.
- Setiap temuan harus diputuskan: `accept`, `reject`, atau `edit`.
- `edit` menyimpan `edited_payload` yang tervalidasi; `write_revision` memakai payload itu. Keputusan otomatis tidak membuat payload `edit`; temuan `edited` tanpa payload yang sah dinormalkan menjadi `accept`.
- Temuan `reject` tidak diterapkan; statusnya menjadi `rejected` dan tetap dihitung belum diperbaiki pada run berikutnya.
- Semua `reject` atau tidak ada temuan yang dapat dieksekusi tetap menghasilkan revisi baru tanpa perubahan dan paket final.
- Bila tidak ada temuan, endpoint manual mencatat audit `final_approval_skipped_no_findings` dan melanjutkan agen; alur baru mencatat audit yang sama secara otomatis.
- Setelah semua keputusan sah, status `running` (atau `awaiting_approval` untuk run warisan) → `running`; node `execute_revisions` berjalan.

### 8.3 Pengiriman paket

- Tidak ada Gerbang 2; paket dibangun dan dikirim setelah Peninjauan Hasil lengkap.
- `execute_revisions` menulis berkas revisi baru dan paket ZIP; `package_and_send` memanggil `send_package`.
- Pengiriman sukses menandai run `completed`, proyek `submitted`, dan menjadwalkan pemantauan referensi.
- Pengiriman gagal menandai run `failed` dengan `error_code`; pengulangan memakai `POST /runs/{run_id}/send` selama Peninjauan Hasil lengkap.
- Penerima selalu allowlist `EMAIL_TEST_RECIPIENTS`.

### 8.4 Urutan resume dan idempotensi

1. Validasi pemilik proyek dan kelengkapan keputusan.
2. Tulis `approvals` + `audit_log` + status run dalam satu transaksi.
3. Commit.
4. Untuk alur baru, graf melanjutkan tanpa jeda; untuk run warisan, resume graf dengan `thread_id = run_id` atau lanjutkan dari tabel domain.
5. Bila resume run warisan gagal, status kembali `awaiting_approval`; permintaan ulang dengan `Idempotency-Key` sama mengembalikan hasil pertama dan tidak menggandakan keputusan. Keputusan otomatis idempoten dan tidak menduplikasi `approvals`, audit, atau event.

### 8.5 Aksi audit

`project.created`, `project.updated`, `consent.granted`, `document.uploaded`, `run.started`, `run.completed`, `run.failed`, `run.cancelled`, `final_approval.decided`, `final_approval_skipped_no_findings`, `revision.written`, `package.sent`, `artifact.report_generated`, `reference.reverified`, `monitoring.alert_created`, `monitoring.alert_acknowledged`.

`project.deleted` dan `project.purged` ditulis ke log aplikasi, bukan `audit_log`, karena seluruh baris audit ikut terhapus bersama proyek. Keduanya hanya memuat hash proyek tanpa isi.

`metadata` hanya berisi angka, status, dan ID; tidak pernah teks proposal. Audit `final_approval.decided` memuat jumlah `accepted`, `edited`, dan `rejected`, serta `auto: true` untuk keputusan otomatis; catatan bebas hanya berada pada `approvals.note`.

---

---

## 9. Triase, Skor Kesiapan, dan Tenggat

### 9.1 Skor kesiapan

- Sumber: run terakhir berstatus `completed` atau run warisan yang sedang menunggu Peninjauan Hasil (`awaiting_approval`).
- `penggugur_open` = jumlah temuan `severity=penggugur` yang belum `fixed` (status `open`, `accepted`, `edited`, atau `rejected`).
- `catatan_open` = jumlah temuan `severity=catatan` yang belum `fixed`.
- Rumus default:

```text
readiness_score = clamp(0, 100, 100 - (20 × penggugur_open) - (5 × catatan_open))
```

- Bobot dapat dikonfigurasi (`READINESS_WEIGHT_PENGGUGUR`, `READINESS_WEIGHT_CATATAN`), tetapi nilai default di atas adalah acuan kontrak.
- Untuk jenis `pendidikan`, temuan berkode sitasi (`SITASI_TANPA_RUJUKAN`, `RUJUKAN_TIDAK_DIKUTIP`, `CITATION_STYLE`, `MIN_REFERENCES`, `CITATION_TWO_WAY`) tidak dihitung dalam `penggugur_open`, `catatan_open`, maupun `readiness_score` karena sitasi bersifat opsional. Bobot default tetap 20/5 untuk ketiga jenis.
- Temuan `fixed` tidak dihitung. Temuan `rejected` tetap dihitung sampai versi baru terbukti memperbaikinya; ini disengaja agar skor tidak menipu.
- Frontend menampilkan hitungan "3 penggugur · 5 catatan" dengan `tabular-nums`, bukan hanya skor.

### 9.2 Tenggat

- `deadline_at` disimpan UTC, ditampilkan WIB.
- `days_remaining_wib` dihitung di backend dengan zona `Asia/Jakarta`.
- `deadline_state`: `on_track` (> 7 hari), `close` (1–7 hari), `overdue` (≤ 0).
- Hitung mundur tidak pernah memakai UTC apa adanya.

---

## 10. Percakapan Ruang Kerja

- Tabel `chat_messages` menyimpan pesan `user`/`assistant` per proyek dan ikut terhapus saat proyek dihapus atau retensi berakhir.
- Riwayat dimuat lewat `GET /projects/{id}/chat`; pesan baru dikirim lewat `POST /projects/{id}/chat`.
- Keputusan agen terstruktur (`reply`, `goal`, `action`) dengan fallback deterministik saat model tidak tersedia; tujuan proyek (`projects.goal`) diperbarui dari pesan pengguna.
- Pemeriksaan dimulai eksplisit dengan tombol **Mulai Pemeriksaan** (`POST /projects/{id}/runs`) atau aksi chat yang eksplisit. Pemeriksaan ulang hanya untuk pemilik, tanpa run aktif, pada proyek `draft`/`needs_revision`/`submitted`, memakai draf terbaru, dan tidak menghapus riwayat run lama.
- Tidak ada tautan baca-saja, token publik, atau akses tamu ke proyek.

---

## 11. Privasi, Retensi, dan Penafian

- Persetujuan pemrosesan data eksplisit sebelum unggah; kotak centang tidak pernah tercentang otomatis.
- Masa simpan 7 hari, hapus otomatis; aktivitas memperpanjang retensi.
- Tidak ada isi proposal di log sistem atau pesan galat.
- Berkas terisolasi per pemilik.
- Setiap laporan memuat penafian: "Hasil ini alat bantu pemeriksaan awal, bukan keputusan resmi lembaga pemberi proposal."
- Istilah terlarang pada API dan UI: "plagiat", "palsu", "dijamin lolos". Gunakan "Perlu Ditinjau", "Ditarik penerbit", "Bermasalah".
- Data demo sintetis; surel demo hanya ke kotak uji tim.
- Penyedia model AI dipilih per lingkungan lewat `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, dan `LLM_DATA_POLICY`. Nilai `synthetic_only` menutup endpoint unggah dokumen; data sintetis hanya dimuat lewat `make seed`. Nilai `no_training` untuk penyedia berbayar yang tidak memakai data untuk pelatihan.
- Panggilan model tidak memakai batas baca (`LLM_TIMEOUT_SECONDS` dihapus pada 1.0.35). Timeout koneksi maksimum 5 detik yang gagal cepat, health-check startup dibatasi maksimum 5 detik tanpa retry, dan panggilan biasa maksimal 2 percobaan dengan jeda retry 1 detik. `UPSTREAM_TIMEOUT` berarti koneksi atau health-check melewati batas waktu, `UPSTREAM_UNAVAILABLE` berarti DNS/koneksi/5xx gagal, `UPSTREAM_RATE_LIMITED` berarti 429, `UPSTREAM_REJECTED` berarti status HTTP non-200 non-retry, dan `INVALID_RESPONSE` berarti badan respons tidak memuat jawaban yang dapat dibaca.
- Janji "proposal Anda tidak dipakai untuk melatih model AI" hanya berlaku bila `LLM_DATA_POLICY=no_training`. Pada `synthetic_only`, unggahan ditolak dengan `403 DATA_POLICY_RESTRICTED` dan alasannya tampil di UI.
- Keputusan penyedia dan rincian ketentuannya tercatat di `PLAN.md` §4.1.

---

## 12. Contoh Payload

### 12.1 Alur bahagia singkat

```text
POST /auth/login                       → access_token
POST /projects                         → project (draft)
POST /projects/{id}/consent            → data_consent_at
POST /projects/{id}/documents (guide)  → document
POST /projects/{id}/documents (draft)  → document v1
POST /projects/{id}/chat               → user + assistant, action none
POST /projects/{id}/runs               → run queued
GET  /runs/{id}/events (SSE)           → thought, plan, tool_call, finding, tool_result (final_approval), tool_result (write_revision), tool_result (send_package), status completed
GET  /runs/{id}/approvals              → status completed, pending_approval=false
GET  /revisions/{id}/diff              → changes
POST /projects/{id}/chat               → assistant + action rerun → run_id baru
```

### 12.2 Event SSE

```json
{ "seq": 7, "type": "tool_call", "tool_name": "query_crossref", "message": "Memeriksa DOI 10.1234/contoh.2021", "payload": { "source": "crossref" }, "created_at": "2026-12-12T08:31:02Z" }
```

```json
{ "seq": 8, "type": "tool_result", "tool_name": "query_crossref", "message": "Ditemukan, metadata cocok", "payload": { "found": true, "retracted": false, "status": "verified" }, "created_at": "2026-12-12T08:31:02Z" }
```

### 12.3 Temuan dengan bukti DOCX

```json
{
  "code": "SPASI_BARIS",
  "title": "Spasi baris 1,15, panduan meminta 1,5",
  "severity": "catatan",
  "confidence": "pasti",
  "evidence": { "guide_page": 14, "draft_page": null, "draft_locator": { "section": 1, "paragraph": 12, "char": 0 } },
  "proposal": { "action": "set_line_spacing", "params": { "value": 1.5 } }
}
```

---

## 13. Riwayat Versi dan Persetujuan

| Versi | Tanggal | Perubahan | Penulis |
|---|---|---|---|
| 1.0.0 | 12 Des 2026 | Draf awal: konvensi, skema 17 tabel, endpoint, 12 alat, state, gerbang | APIP |
| 1.0.1 | 12 Des 2026 | Perbaikan hasil audit: transisi status proyek/run/temuan, autentikasi SSE, endpoint stream token/attempts/artifacts/share-links, kunci dedupe referensi, konsistensi aksi margin dan skema payload | APIP |
| 1.0.2 | 12 Des 2026 | Aturan penyedia model AI: variabel `LLM_BASE_URL`/`LLM_MODEL`/`LLM_DATA_POLICY`, janji tanpa pelatihan dibatasi pada `no_training`, kode galat `403 DATA_POLICY_RESTRICTED` pada unggah dokumen | APIP |
| 1.0.3 | 13 Des 2026 | Medan aditif hasil `measure_format` DOCX: `sections[].typography`, `runs[].section_index`, aturan nilai dominan, pembulatan, `lineRule` non-auto, dan bentuk `page_numbers` saat tidak ada | APIP |
| 1.0.4 | 13 Des 2026 | Perincian hasil `measure_format` PDF: pembentukan bagian dari ukuran halaman, batas margin dari kotak teks, arti `paragraph_index`, deteksi nomor halaman, dan urutan peringatan | APIP |
| 1.0.5 | 13 Des 2026 | Medan payload aditif panel pelacakan 2.6 disetujui: `plan.status`, `tool_call`/`tool_result.duration_ms`, `progress.checked_refs`/`total_refs`, `eta_seconds`, `gate`; ditambah aturan urutan panggilan alat, paginasi event, `after_seq` menang atas `Last-Event-ID`, batas payload 4 KB dan pesan 300 karakter, serta perintah seed demo | APIP |
| 1.0.6 | 13 Des 2026 | Rincian pustaka aturan 2.3: arti `library`/`cached`, pencarian cache per skema/lembaga/tahun, `force_refresh` menaikkan versi dan mengarsipkan versi lama, bentuk tabel `structured`, aturan `model` selalu `draft`, medan aditif `warnings`, nama ruleset, serta autentikasi/paginasi `GET /rulesets` | APIP (draf agent, menunggu tinjauan) |
| 1.0.7 | 13 Des 2026 | Rincian pemeriksaan 2.4–2.5: pola sitasi APA/IEEE dan `auto`, heading pustaka, normalisasi dan ambang 90, arti indeks/halaman/paragraf, pemetaan kode aturan ke batas angka, `budget_itemized_total`, deteksi durasi/anggota/judul, bentuk `mismatches`, serta bukti temuan | APIP (draf agent, menunggu tinjauan) |
| 1.0.8 | 13 Des 2026 | Daftar proyek 2.7: medan aditif `scheme_code`, `institution`, `readiness_score`, `created_at`; `q` mencari judul atau nama skema; urutan status dan tenggat; catatan bahwa ringkasan referensi menyusul Fase 3 | APIP (draf agent, menunggu tinjauan) |
| 1.0.9 | 14 Des 2026 | Daftar proyek 2.7: medan aditif opsional `document_badge`, `finding_summary`, `reference_summary`, `retracted_count`; frontend memakai nilai fallback "Belum diperiksa" bila kosong | APIP (draf agent, menunggu tinjauan) |
| 1.0.10 | 14 Des 2026 | Rantai verifikasi referensi 3.1: kolom `raw_hash` dan kunci dedupe, urutan Crossref → OpenAlex → DOAJ, aturan berhenti/ lanjut, skor `authors`, kueri DOAJ, status `problem` untuk artikel ditarik, penyimpanan percobaan, ringkasan referensi terisi pada daftar proyek; `POST /references/{id}/reverify` ditunda ke 4.5 | APIP (draf agent, menunggu tinjauan) |
| 1.0.11 | 14 Des 2026 | Buat Proyek 2.8: enum `citation_style` dan kolom `projects.citation_style`, medan `citation_style` pada `POST`/`PATCH /projects`; kolom `rulesets.deadline_at` serta medan `deadline_at`/`deadline_label` pada `GET /rulesets`; panduan opsional pada `POST /runs` bila ruleset aktif cocok; alur satu tombol dan pemakaian ulang proyek saat unggahan gagal | TEGUH (draf agent, disetujui frontend; menunggu tinjauan APIP) |
| 1.0.12 | 15 Des 2026 | Memori antarversi 4.4: `GET /projects/{id}/runs` dengan medan aditif `finding_codes` dan `fixed_codes`, urutan terbaru lebih dulu, paginasi; pencatatan temuan `fixed` saat triase run baru menghitung skor; penjelasan memori oleh `findings.code` | APIP (draf agent) |
| 1.0.13 | 15 Des 2026 | Pemantauan pascapengajuan 4.5: tabel `monitoring_jobs`/`monitoring_alerts`, penjadwal `schedule_monitoring`, medan aditif payload `GET /projects/{id}/monitoring`, `run-now` sinkron dengan angka sebenarnya, `POST /references/{id}/reverify` kini tersedia lewat antrean yang sama, proyek berpindah `submitted` setelah paket terkirim, alert `retraction`/`source_unavailable` tidak berulang | APIP (draf agent) |
| 1.0.14 | 15 Des 2026 | Pelacak tenggat 3.5: `GET /projects/{id}/readiness` mengembalikan hitung mundur WIB (`days_remaining_wib`, `deadline_label`, `deadline_state`) dan jumlah penggugur/catatan terbuka; medan aditif `deadline_state` disertakan pada objek proyek dan baris `GET /projects` | APIP (draf agent, menunggu tinjauan TEGUH) |
| 1.0.15 | 15 Des 2026 | Catatan konsumsi frontend Ruang Kerja 2.9 tanpa medan wajib baru: pemetaan temuan §5.7 (bukti, keyakinan, proposal), fallback sementara ke ringkasan `findings` dari `GET /runs/{id}/approvals` selama endpoint temuan belum tersedia di backend, panel gangguan dari percobaan ketiga sumber §5.8, `POST /references/{id}/reverify` 202 antrean, dan tanda revisi hanya state peramban tanpa menulis permanen/menembus gerbang | TEGUH (draf agent, menunggu tinjauan TEGUH/APIP) |
| 1.0.16 | 16 Des 2026 | Catatan konsumsi frontend Gerbang Persetujuan 3.6 tanpa medan wajib baru: perbandingan dari `findings` + `revisions_preview`, `POST /runs/{id}/gate1` dan `/gate2` ber-`Idempotency-Key` dengan `edited_payload` §6.11, peran dari `GET /auth/me` + `reviewer.id`, unggah pengesahan PDF lewat `POST /projects/{id}/documents`, catatan lokal saat respons unggah tidak mengembalikannya, dan penanganan jujur saat daftar temuan tidak dikirim pada Gerbang 2 | TEGUH (draf agent, menunggu tinjauan TEGUH/APIP) |
| 1.0.17 | 16 Des 2026 | Eksekusi revisi 4.1: catatan implementasi `write_revision` (aksi format diterapkan, `normalize_citation_style` manual, idempotensi per run, `dry_run`, medan aditif `skipped_count`/`warnings_count`/`base_document_id`/`version_label`, penolakan PDF), rincian endpoint revisi/diff/berkas §5.10, serta pengikatan paket dan hash pada otorisasi Gerbang 2 §6.12 | APIP (draf agent, menunggu tinjauan APIP) |
| 1.0.18 | 16 Des 2026 | Pengetatan Gerbang 2 3.6/4.3: backend mewajibkan dokumen pengesahan sebelum keputusan dan alasan non-kosong untuk penolakan; kode galat aditif `ENDORSEMENT_REQUIRED` dan `REJECTION_REASON_REQUIRED`; alasan tetap pada `approvals.note` dan audit hanya memuat panjang catatan | APIP/TEGUH (disetujui 17 Des 2026) |
| 1.0.19 | 17 Des 2026 | Riwayat 3.7: endpoint audit/artifact/hapus proyek; lifecycle audit aman; metadata versi otoritatif pada linimasa run; lampiran audit PDF server-side; karakterisasi aktor sistem; purge retensi idempoten | APIP/TEGUH (draf agent, menunggu tinjauan) |
| 1.0.20 | 17 Des 2026 | Proposal Type 3 Jenis: enum `proposal_type` (`penelitian`, `pengabdian`, `pendidikan`) di projects dan rulesets (bagian kunci cache), build_checklist, state agen; sitasi & verifikasi referensi hanya penelitian & pengabdian; Pendidikan opsional | APIP |
| 1.0.21 | 18 Des 2026 | Autentikasi & akun 2.10: koreksi hash `hashlib.scrypt`; rincian register, permintaan/konfirmasi reset sandi, token 32 byte sebagai hash SHA-256, berlaku 15 menit, sekali pakai, tautan `/reset-sandi?token=…`, respons 202 anti-enumerasi | APIP (draf agent, menunggu tinjauan APIP/TEGUH) |
| 1.0.22 | 19 Des 2026 | Sesi geser 2.10: masa berlaku token default 60 menit; setiap request terautentikasi menerbitkan token baru lewat header `X-Refreshed-Token`; CORS mengekspos header; setelah 60 menit tanpa aktivitas wajib masuk ulang; beranda mewajibkan sesi | APIP/TEGUH (draf agent, menunggu tinjauan) |
| 1.0.23 | 19 Des 2026 | Peran peneliti dan Peninjauan Hasil tunggal: hapus peran peninjau, `reviewer_id`, Gerbang 1/2, `authorize`, `awaiting_gate1`/`awaiting_gate2`/`awaiting_review`; tambah `awaiting_approval`, `POST /runs/{id}/final-approval`, `INCOMPLETE_APPROVAL`, `APPROVAL_NOT_PENDING`; persetujuan hanya pemilik; tautan baca-saja tanpa login berlaku 1–30 hari (default 7) | APIP (draf agent, menunggu tinjauan) |
| 1.0.24 | 19 Des 2026 | Implementasi backend tautan baca-saja tanpa login (Tahap 2): tabel `share_links` + migrasi `0012_tautan_baca_saja`, endpoint `POST/GET /projects/{id}/share-links`, `DELETE /share-links/{id}`, `GET /share/{token}` dengan `X-Robots-Tag: noindex`, batas 1–30 hari dibatasi retensi, 404/410/429, audit `share.created`/`share.revoked` | APIP (draf agent, menunggu tinjauan) |
| 1.0.25 | 22 Des 2026 | Event `thought` aditif: enum `run_event_type` + `thought`, payload `{source, summary, planner}`, dikirim sebelum `tool_call`/`plan` terkait; `planner` `"model"` atau `"fallback_deterministic"`; `summary` bebas isi proposal | APIP (draf agent, menunggu tinjauan) |
| 1.0.26 | 22 Des 2026 | Rencana kerja berbasis `goal`: `plan_work` memuat `goal` (`runs.goal` → `projects.goal` → default netral), `proposal_type`, format draf, tenggat WIB, ringkasan ruleset, katalog 12 alat; validasi langkah model (action dikenal, dependensi keras, tanpa duplikat) dan buang langkah tidak valid; fallback ke rencana kanonik + event `plan` berisi `planner`/`reason`; medan aditif `PlanStep.reason` | APIP (draf agent, menunggu tinjauan) |
| 1.0.27 | 22 Des 2026 | Usulan pengganti aditif: kolom `references.replacement`, medan `replacement` pada objek referensi, `replacement_proposals` pada `GET /runs/{run_id}/approvals` dan payload interrupt Peninjauan Hasil, kode galat `REFERENCE_NOT_FOUND`, catatan implementasi `find_replacement` (batas 20 detik, skor 0–100, buang kandidat ditarik/duplikat/asal, skip jujur tanpa target) | APIP (draf agent, menunggu tinjauan) |
| 1.0.28 | 22 Des 2026 | Ekstraksi aturan via model: graf meneruskan provider ke `build_checklist` (hanya dipakai bila panduan tanpa tabel); aturan model dipaksa `check_method=model` dan `severity=catatan`, tetap `draft` + `needs_human_review=true`; event `thought` sebelum `tool_call`; payload aditif `tool_result` `build_checklist` `extraction` (`table`/`model`/`fallback`) dan `reason` | APIP (draf agent, menunggu tinjauan) |
| 1.0.29 | 22 Des 2026 | Rapikan state & kontrak: `AgentState` sumber kebenaran, `AgentGraphState` subset operasional dengan `goal`; hapus `finalize_audit` dari diagram/tabel node; §7.5 jujur menyebut `InMemorySaver` + tabel domain sebagai sumber kebenaran (tanpa saver PostgreSQL) | APIP (draf agent, menunggu tinjauan) |
| 1.0.30 | 22 Des 2026 | Diagnosa dan degradasi model AI: endpoint `GET /meta/llm` (tanpa auth, `no-store`) berisi `configured`/`reachable`/`last_error`/`checked_at`; health-check startup satu panggilan singkat tanpa retry; timeout koneksi 5 detik, retry model maksimal 2 percobaan; event `status` aditif `kind: "llm_degraded"` idempoten satu kali per run; badge frontend "Mode tanpa model AI" | APIP (draf agent, menunggu tinjauan) |
| 1.0.31 | 22 Des 2026 | Sprint A alur live digabung dengan Fase 3: endpoint temuan, enam alat kanonik, checkpointer `AsyncPostgresSaver` di lifespan untuk PostgreSQL, klien OpenAlex/DOAJ bersama (`OPENALEX_MAILTO`, `OPENALEX_API_KEY`), kode audit `UPSTREAM_TIMEOUT`/`UPSTREAM_RATE_LIMITED`/`UPSTREAM_UNAVAILABLE`, seed demo dengan draf DOCX nyata dan 18 aturan panduan; worker antrean opsional `WORKER_ENABLED=false` (bawaan graf 11 tahap yang dijadwalkan endpoint); tanpa perubahan bentuk endpoint | APIP (draf agent, menunggu tinjauan) |
| 1.0.32 | 24 Des 2026 | Tenggat, skema, dan gaya pustaka opsional: `POST /projects` menerima `deadline_at`, `scheme_code`, `scheme_name`, `citation_style` opsional (default `null`/`""`/`""`/`auto`); migrasi `0015_proyek_tanpa_tenggat` menjadikan `projects.deadline_at` nullable; pencocokan ruleset aktif memakai `institution + year + proposal_type` (plus `scheme_code` bila diisi) dengan fallback tahun WIB saat ini; `build_checklist` `scheme_code` kosong memakai nama `Pustaka Aturan Umum {year}`; medan tenggat (`deadline_at`, `deadline_label`, `days_remaining_wib`, `deadline_state`) dipertahankan usang dan bernilai `null` bila tanpa tenggat; urutan daftar proyek menaruh tenggat `null` terakhir lalu `created_at` terbaru; UI menghapus tampilan tenggat serta pilihan skema/gaya pustaka | APIP/TEGUH (draf agent, menunggu tinjauan) |
| 1.0.33 | 24 Des 2026 | Perubahan internal tanpa perubahan payload: ekstraksi aturan prosa dipecah per bagian maksimal 10.000 karakter dan digabung berurutan; kegagalan sebagian dicatat, semua gagal tetap `PARSE_FAILED`; jalur tabel tetap tanpa model; log kegagalan model memuat pemanggil, kode, jumlah percobaan, dan durasi percobaan terakhir tanpa isi prompt; modal konfirmasi hapus proyek di Riwayat dan Beranda memakai `DELETE /projects/{id}` yang sudah ada | APIP/TEGUH (draf agent, menunggu tinjauan) |
| 1.0.34 | 25 Des 2026 | Sprint D tiga jenis proposal: ruleset demo `PPS-2026` (21 aturan) dan `PD-2026` (18 aturan non-sitasi), aturan teks struktur/administratif `check_compliance` §6.4 (aditif `blocks`), flag `citation_required` dan hasil `skipped` pada `crosscheck_citations` §6.5, `proposal_type` + `by_proposal_type` pada `check_numbers` §6.6, `proposal_type` di `AgentGraphState` dan skip sitasi/referensi Pendidikan §7.1, pengecualian temuan sitasi Pendidikan pada skor kesiapan §9.1, tiga draf uji per jenis di `fixtures/` | APIP (draf agent, menunggu tinjauan) |
| 1.0.35 | 25 Des 2026 | Pipeline selesai otomatis tanpa jeda Peninjauan Hasil: node `final_approval` memutuskan temuan otomatis atas nama pemilik dengan audit `auto: true`, agen membuat baris `approvals` melalui layanan otomatis, tanpa `interrupt`/event `gate`/`awaiting_approval` pada alur baru; endpoint manual, enum `awaiting_approval`, dan jalur resume dipertahankan untuk run warisan; `LLM_TIMEOUT_SECONDS` dihapus dan panggilan model tanpa batas baca (koneksi 5 detik, health-check 5 detik, retry tetap); progres frontend memakai penyebut langkah non-`skipped` | APIP (draf agent, menunggu tinjauan) |
| 1.0.37 | 27 Des 2026 | Rencana kerja kanonik 15 langkah: `plan_work` selalu mengembalikan daftar utuh (model hanya mengisi label/alasan), worker dan node graf menandai setiap langkah termasuk `query_crossref`/`query_openalex`/`query_doaj`, langkah `final_approval` otomatis ditandai `done`, dan rencana ditutup setelah run selesai; frontend Ruang Kerja tidak lagi memaksa status `running`/"Menunggu Anda", layar Persetujuan menghapus tanda centang temuan serta unggah pengesahan opsional dari UI (backend dipertahankan), dan tombol unduh revisi hanya tampil untuk revisi run aktif yang memiliki perubahan nyata | APIP/TEGUH (draf agent, menunggu tinjauan) |
| 1.0.36 | 26 Des 2026 | Integritas Peninjauan Hasil otomatis dan UI jujur: medan proyek aditif `updated_at` dan `awaiting_approval` untuk pemilih proyek serta badge sidebar; respons replay `POST /runs/{id}/final-approval` memuat `"replayed": true` sedangkan respons pertama tidak; frontend menampilkan state `completed` baca-saja (temuan selesai dari `GET /runs/{id}/findings`, status otomatis dari audit) dan aksi bulk "Setujui Semua" hanya untuk run warisan `awaiting_approval` lewat endpoint lama dengan `Idempotency-Key`; halaman `/persetujuan` memilih proyek nyata, `/ruang-kerja` dan `/riwayat` membuka proyek terbaru; copy Kendali Peneliti membedakan run otomatis dan run warisan | APIP/TEGUH (draf agent, menunggu tinjauan) |
| 1.0.38 | 31 Des 2026 | Percakapan Ruang Kerja dan penghapusan total tautan baca-saja: tambah `GET/POST /projects/{id}/chat`, tabel `chat_messages`, migrasi `0016_chat_dan_hapus_tautan` yang menghapus `share_links`; `POST /projects` menerima `goal` aditif; `POST /projects/{id}/runs` mengizinkan pemeriksaan ulang proyek `draft`/`needs_revision`/`submitted` tanpa run aktif memakai draf terbaru; UI Ruang Kerja memakai percakapan agen dengan panel artefak, tombol eksplisit Mulai Pemeriksaan, dan pemeriksaan ulang dari chat | APIP/TEGUH (draf agent, menunggu tinjauan) |

| Peran | Nama | Status | Tanggal |
|---|---|---|---|
| Backend/agen | APIP | ✅ Menyetujui draf 1.0.0–1.0.5 | 13 Des 2026 |
| Frontend | TEGUH | ✅ Menyetujui draf 1.0.0; 1.0.1–1.0.11 hanya menambah dan memperjelas, tidak memutus kompatibilitas (1.0.11 disetujui untuk 2.8) | 14 Des 2026 |
| Backend/agen | APIP | ⬜ Menunggu tinjauan 1.0.6–1.0.11 | — |
| Backend/agen | APIP | ✅ Menyetujui 1.0.18 untuk Gerbang 2 3.6/4.3 | 17 Des 2026 |
| Frontend | TEGUH | ✅ Menyetujui 1.0.18 dan layar 3.6 | 17 Des 2026 |

**Catatan pembuka untuk frontend.** Kerangka tipe TypeScript boleh diturunkan dari §3 (enum), §5 (endpoint), dan §6 (bentuk temuan/referensi). Mock data untuk pengembangan awal akan disiapkan pada subfase 1.5 di `fixtures/api/`; sampai itu ada, gunakan contoh payload di §12.
