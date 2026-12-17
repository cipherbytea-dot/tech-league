# PLAN.md — Telisik

Sumber kebenaran untuk jadwal, fase, status, log keputusan, dan pemotongan lingkup. Diperbarui setiap akhir sesi oleh agent yang mengerjakan (aturan lengkap: `AGENTS.md`). README tidak berisi informasi status; semua status hidup di berkas ini.

**Cara baca status:** ⬜ belum mulai · 🔄 sedang berjalan · ✅ selesai · ⚠️ molor atau terblokir.

**Cara baca penomoran:** proyek dibagi menjadi **Fase 1 sampai 5** (satu fase per minggu pengerjaan). Setiap fase dipecah menjadi **subfase bernomor** (`1.1`, `1.2`, …) sebagai unit kerja terkecil yang dilaporkan. Setiap subfase punya satu kriteria selesai yang terukur, satu pemilik (anggota tim penanggung jawab review), satu **jalur** kerja (`B`, `F`, `L` — lihat Peta Jalur di §2), dan satu penanda **pengerja** (AI agent / AI + manusia / Manusia).

**Aturan perubahan:** mengubah lingkup, menambah fitur, menggeser tanggal fase, atau mengubah nomor subfase wajib ditulis di Log Keputusan (tanggal, keputusan, alasan). Tanpa entri di sana, perubahan tidak sah. Lingkup kanonik di bawah dilindungi `AGENTS.md` §5.

---

## 1. Lingkup Kanonik (terkunci)

| Kanonik | Nilai |
|---|---|
| Fitur utama | 5 (pengukuran berkas asli, pemeriksaan kepatuhan & konsistensi, verifikasi referensi berlapis, perbaikan tereksekusi + persetujuan dua peran, memori versi & pemantauan pascapengajuan) |
| Alat agen | 12 kanonik: `read_document`, `measure_format`, `build_checklist`, `check_compliance`, `crosscheck_citations`, `check_numbers`, `query_crossref`, `query_openalex`, `query_doaj`, `find_replacement`, `write_revision`, `send_package` (plus satu penjadwal pemantauan di luar jumlah kanonik) |
| Kendali manusia | 1 persetujuan pemrosesan data + 2 gerbang (Gerbang 1 pengusul per temuan, Gerbang 2 peninjau untuk pengiriman) |
| Status referensi | 3: `verified` hijau, `review` kuning, `problem` merah |
| Kelas temuan | 2: penggugur, catatan |
| Retensi data | 7 hari, hapus otomatis |
| Pelanggan utama | Peneliti pemula (dosen muda / mahasiswa pascasarjana), satu proposal hibah pemula |
| Layanan verifikasi | Crossref → OpenAlex → DOAJ (rantai fallback), Retraction Watch via Crossref |

Detail alasan dan pemetaan kriteria penilaian: `PONDASI_PROYEK.md`.

---

## 2. Fase Pengerjaan

### Peta Jalur Pengerjaan

Proyek berjalan di **tiga jalur paralel**. Mayoritas pengerjaan adalah **non-UI**: 28 dari 34 subfase berada di jalur backend/agen dan lintas — UI hanya 6 subfase (lima layar + panel pelacakan), karena antarmuka Telisik memang ringkas dan mengikuti desain yang sudah jadi di `referensi-ui/`. Tulang punggung proyek adalah mesin pemeriksaan dan mesin verifikasi di jalur `B`.

| Jalur | Kode | Isi | Pemilik | Jumlah subfase |
|---|---|---|---|---|
| Backend & Agen (non-UI) | `B` | Mesin pemeriksaan (pengukuran DOCX/PDF, lintas-cek sitasi, konsistensi angka), pustaka aturan, mesin verifikasi referensi (rantai tiga sumber, kecocokan metadata, status penarikan), triase & skor, pelacak tenggat, perbaikan tereksekusi, dua gerbang persetujuan, memori antarversi, pemantauan pascapengajuan | APIP | 19 |
| Frontend & Antarmuka (UI) | `F` | Lima layar Next.js + panel pelacakan agen; implementasi mengikuti `referensi-ui/` dan `DESIGN.md` | TEGUH | 6 |
| Lintas & Non-Teknis | `L` | Dokumen root, repositori GitHub, deployment, pengujian menyeluruh, proposal/poster/video, finalisasi | Semua / Anggota 3 & 4 | 9 |

Rincian jalur `B` per fase: Fase 1 → 1.2, 1.3, 1.5, 1.6 · Fase 2 → 2.1–2.5 · Fase 3 → 3.1–3.5 · Fase 4 → 4.1–4.5.
Rincian jalur `F`: 2.6 panel agen, 2.7 Beranda, 2.8 Buat Proyek, 2.9 Ruang Kerja, 3.6 Gerbang Persetujuan, 3.7 Riwayat.
Rincian jalur `L`: 1.1, 1.4, 4.6, 4.7, 4.8, 5.1–5.4.

**Kolom Pengerja** pada setiap tabel subfase menandai siapa yang melaksanakan pekerjaan:

- **AI agent** — agent coding menulis kode dan data di cabang, push ke GitHub tiap sesi (`AGENTS.md` §6); **wajib ditinjau manusia sesuai jalur (APIP/TEGUH), dan agent tidak pernah merge sendiri**.
- **AI + manusia** — AI menyiapkan atau menjalankan sebagian; manusia melakukan bagian yang menyangkut kredensial, keputusan, atau penilaian.
- **Manusia** — sepenuhnya manusia; agent hanya boleh membantu persiapan bila diminta.

Distribusi: **24 subfase dikerjakan AI agent · 3 campuran (1.1, 4.6, 4.7) · 7 sepenuhnya manusia**. Batas yang tidak pernah berubah: AI tidak pernah memberi persetujuan gerbang, tidak pernah menyentuh kredensial, tidak pernah menandatangani dokumen lomba, dan tidak pernah meng-merge pull request sendiri.

### Ringkasan Fase

| Fase | Minggu | Tanggal | Fokus | Status |
|---|---|---|---|---|
| Fase 1 | 1 | 7–13 Des 2026 | Fondasi sistem non-UI: kontrak API, skema DB, repo GitHub, data dummy, uji coba API | 🔄 |
| Fase 2 | 2 | 14–20 Des 2026 | Mesin pemeriksaan backend (5 pemeriksa) + tiga layar awal | ⬜ |
| Fase 3 | 3 | 21–27 Des 2026 | Mesin verifikasi referensi backend + dua layar persetujuan | 🔄 |
| Fase 4 | 4 | 28 Des 2026–3 Jan 2027 | Perbaikan tereksekusi, dua gerbang, memori & pemantauan, rilis | ⬜ |
| Fase 5 | 5 | 4–6 Jan 2027 | Finalisasi dan pengumpulan | ⬜ |

### Fase 1 — Fondasi Sistem & Data (non-UI) (Minggu 1, 7–13 Des 2026) · Status: 🔄

| No | Subfase | Jalur | Kriteria selesai | Pemilik | Pengerja | Status |
|---|---|---|---|---|---|---|
| 1.1 | Dokumen root & acuan visual | L | PONDASI_PROYEK.md, AGENTS.md, PLAN.md, DESIGN.md, README.md siap; 32 render resmi tersedia di `referensi-ui/` (25 desktop, 7 seluler 390px) | APIP + TEGUH | AI + manusia | ✅ |
| 1.2 | Kontrak API & skema basis data | B | `docs/KONTRAK_API.md` berisi skema DB, kontrak antarmuka frontend–backend, parameter dan keluaran 12 alat; disetujui frontend pada hari yang sama | APIP + TEGUH | AI agent | ✅ |
| 1.3 | Keputusan penyedia model AI | B | Penyedia terpilih; ketentuan penyimpanan datanya sudah dibaca dan dicatat di Log Keputusan | APIP | Manusia | ✅ |
| 1.4 | Setup repositori GitHub | L | Remote terpasang, push pertama `main` oleh pengguna, riwayat publik tanpa rahasia; proteksi cabang `main` bersifat opsional-disarankan (`AGENTS.md` §6 butir 5) | Pengguna + APIP | Manusia | ✅ |
| 1.5 | Data dummy minimal | B | `fixtures/` berisi 1 panduan fiktif, 1 draf DOCX fiktif, rekaman respons Crossref/OpenAlex/DOAJ; `make seed` berjalan | APIP | AI agent | ✅ |
| 1.6 | Uji coba sumber metadata | B | Panggilan Crossref dan OpenAlex berhasil diuji; batas laju dan medan penarikan `updated-by`/`update-to` terdokumentasi | APIP | AI agent | ✅ |

### Fase 2 — Mesin Pemeriksaan + Tiga Layar Awal (Minggu 2, 14–20 Des 2026) · Status: 🔄

| No | Subfase | Jalur | Kriteria selesai | Pemilik | Pengerja | Status |
|---|---|---|---|---|---|---|
| 2.1 | Pengukuran format DOCX | B | `measure_format` membaca margin/huruf/spasi per bagian dokumen; cocok seluruhnya pada 10 draf uji; uji tanpa jaringan | APIP | AI agent | ✅ |
| 2.2 | Pengukuran format PDF | B | Perkiraan dengan label `confidence` perkiraan; pesan pengarahan ke DOCX tampil | APIP | AI agent | ✅ |
| 2.3 | Pustaka aturan | B | Aturan tersimpan per skema/tahun/lembaga; percabangan "lewati ekstraksi bila sudah ada" berjalan | APIP | AI agent | ✅ |
| 2.4 | Lintas-cek sitasi dua arah | B | `crosscheck_citations` menghasilkan dua daftar (kutipan tanpa pustaka, pustaka tanpa kutipan); terdeteksi seluruhnya pada 20 entri uji; deterministik | APIP | AI agent | ✅ |
| 2.5 | Pemeriksaan konsistensi angka | B | `check_numbers` mendeteksi seluruhnya pada 5 draf uji (anggaran, durasi, anggota, kecocokan judul) | APIP | AI agent | ✅ |
| 2.6 | Panel pelacakan agen | F | Rencana kerja dan jejak pemanggilan alat terlihat di layar Ruang Kerja | APIP + TEGUH | AI agent | ✅ |
| 2.7 | Frontend: Beranda | F | Layar sesuai `referensi-ui/`: daftar proyek, skor kesiapan, tenggat | TEGUH | AI agent | ✅ |
| 2.8 | Frontend: Buat Proyek | F | Unggah dua berkas + kotak persetujuan data eksplisit (tidak tercentang otomatis) sesuai `referensi-ui/` | TEGUH | AI agent | ✅ |
| 2.9 | Frontend: Ruang Kerja | F | Temuan dengan halaman bukti dan label keyakinan; rantai fallback terlihat; sesuai `referensi-ui/` | TEGUH | AI agent | 🔄 |

> 2.6: panel frontend (Ruang Kerja, layar pelacakan, strip rencana, jejak alat, SSE + fallback polling, mode demo) sudah di `main`; sisi backend (FastAPI, tabel `runs`/`run_events`, `GET /runs/{id}`, daftar + SSE event, cancel, proyek, meta alat, seed demo) selesai dengan kontrak 1.0.5. Uji asap panel live lolos 13 Des 2026 atas pengamatan APIP: proyek, run, strip rencana, jejak alat, progres/ETA, dan banner Gerbang 1 tampil dari API sungguhan dengan `NEXT_PUBLIC_TRACKING_DEMO=0`. Status ✅ menunggu merge PR #7.
>
> 2.7: Beranda `Proposal Saya` menggantikan halaman perkenalan, dengan kartu ringkasan, filter status, pencarian judul/skema, tabel proyek, kondisi kosong, dan mode demo. Backend menambah `GET /projects` per peran serta seed empat proyek lintas status; kontrak naik ke 1.0.8 (aditif). Ringkasan referensi sengaja ditunda sampai Fase 3 dan tampil sebagai "Belum diperiksa". Status ✅ merge PR #16 pada 13 Des 2026.
>
> 2.7 (penyesuaian visual): Beranda disamakan piksel demi piksel dengan render `referensi-ui/07`–`11` dan `27`: header, kartu ringkasan, tab filter, tabel, footer, kondisi kosong, dan tabel seluler bergulir horizontal. Kontrak naik ke 1.0.9 (aditif): `document_badge`, `finding_summary`, `reference_summary`, `retracted_count` pada `GET /projects`. Status ✅ menunggu tinjauan visual TEGUH dan merge PR #18.
>
> 2.8: layar `Buat Proyek` (`/projects/new`) mengikuti render `referensi-ui/`12 dan 28: formulir empat bagian, panel "Yang Akan Diperiksa", kartu batasan, dan kotak persetujuan data yang tidak pernah tercentang otomatis. Satu tombol menjalankan urutan `POST /projects` → `POST /consent` → unggah panduan (opsional) → unggah draf `v1` → `POST /runs` lalu pindah ke Ruang Kerja. Kontrak naik ke 1.0.11 (aditif): `citation_style`, `rulesets.deadline_at`/`deadline_label`, dan panduan opsional saat ruleset aktif cocok. Frontend selesai dan teruji tanpa jaringan; backend `POST /projects`, `/consent`, `/documents`, `/runs`, `GET /projects/{id}/documents`, dan `GET /documents/{id}/file` kini tersedia sesuai kontrak 1.0.14 (tanpa perubahan kontrak baru). Mode demo `NEXT_PUBLIC_TRACKING_DEMO=1` memakai klien sintetis dan mengarah ke Ruang Kerja demo.
>
> 2.8 (backend): implementasi mencakup kolom `projects.citation_style` dan `rulesets.deadline_at` lewat migrasi `0007_buat_proyek`, endpoint proyek/consent, unggah multipart dengan `Idempotency-Key`, validasi ekstensi + magic bytes DOCX/PDF, batas `MAX_UPLOAD_MB`, dedupe SHA-256 per proyek/jenis, gerbang persetujuan data dan `LLM_DATA_POLICY`, penyimpanan lokal bervolume terisolasi dengan kunci relatif kontrak §1.7, perluasan retensi 7 hari pada unggah dan mulai run, serta `POST /projects/{id}/runs` dengan fallback panduan/draf terbaru dan aturan aktif. Uji deterministik `backend/tests/test_buat_proyek.py` (25 uji) memakai fixtures sintetis tanpa jaringan. Status ✅ backend selesai dan didorong lewat PR #30, menunggu tinjauan APIP serta merge.
>
> 2.9: Ruang Kerja audit `/projects/[projectId]/ruang-kerja` mengikuti render 14–17 dan 29: strip 5 langkah agen, tab Temuan (kelompok penggugur/catatan, badge status bersama, kartu detail dengan halaman bukti panduan/draf dan label keyakinan, modal Tandai untuk Revisi) dan tab Daftar Pustaka (urutan prioritas tinjauan, badge status bersama, jejak sumber terbuka Crossref → OpenAlex → DOAJ, tabel perbandingan metadata, saran rujukan pengganti). Gangguan layanan pustaka terdeteksi dari percobaan ketiga sumber; tombol coba ulang memanggil `POST /references/{id}/reverify` (antrean 202) dan “Tinjau Format Dulu” kembali ke Temuan. Tanda revisi modal hanya state peramban: tidak menulis permanen, tidak mengubah berkas asli, tidak menembus gerbang. Status run `queued`/`running` tetap memakai pelacakan 2.6; status gerbang/akhir menampilkan ruang kerja audit. Mode demo statis sintetis (8 temuan, 15 rujukan) dikendalikan `?tab=temuan|pustaka` dan `?skenario=offline` (alias `?demo=offline`). Kontrak 1.0.15 mencatat konsumsi frontend secara aditif tanpa medan wajib baru; backend `GET /runs/{run_id}/findings` dan `GET /findings/{finding_id}` belum tersedia sehingga mode live sementara memakai ringkasan `findings` dari `GET /runs/{id}/approvals` dengan pemberitahuan jujur. Uji frontend deterministik total 133 lulus; lint, typecheck, dan build hijau. Status 🔄 frontend selesai di PR 2.9, menunggu tinjauan TEGUH, merge manusia, dan endpoint temuan APIP.

### Fase 3 — Mesin Verifikasi Referensi + Dua Layar Persetujuan (Minggu 3, 21–27 Des 2026) · Status: 🔄

| No | Subfase | Jalur | Kriteria selesai | Pemilik | Pengerja | Status |
|---|---|---|---|---|---|---|
| 3.1 | Rantai fallback tiga sumber | B | Crossref → OpenAlex → DOAJ berjalan; penurunan kuning palsu minimal 30 persen pada 20 referensi uji | APIP | AI agent | ✅ |
| 3.2 | Kecocokan metadata | B | Ketiganya referensi uji yang memakai identitas asli milik artikel lain tertandai Perlu Ditinjau | APIP | AI agent | ✅ |
| 3.3 | Status penarikan artikel | B | Medan `updated-by`/`update-to` terbaca; referensi ditarik tampil merah "ditarik oleh penerbit" | APIP | AI agent | ✅ |
| 3.4 | Triase & skor kesiapan | B | Temuan terpisah penggugur/catatan; skor "3 penggugur · 5 catatan" tampil | APIP | AI agent | ✅ |
| 3.5 | Pelacak tenggat | B | Hitung mundur per skema memakai zona waktu WIB, beserta jumlah penggugur yang belum beres | TEGUH | AI agent | ✅ |
| 3.6 | Frontend: Gerbang Persetujuan | F | Menerima/menyunting/menolak per temuan satu per satu + diff versi, sesuai `referensi-ui/` | TEGUH | AI agent | ✅ |
| 3.7 | Frontend: Riwayat | F | Jejak audit tanpa isi proposal + progres antarversi, sesuai `referensi-ui/` | TEGUH | AI agent | 🔄 |

> 3.2: tiga referensi uji ber-DOI yang memakai identitas artikel lain kini tertandai `review`/Perlu Ditinjau dengan skor medan tersimpan: `ref-10` (Crossref), `ref-20` (OpenAlex), dan `ref-21` (DOAJ). Rantai berhenti pada sumber pertama yang menemukan DOI tetapi gagal ambang. Benchmark 3.1 tetap dihitung atas 20 referensi lama (11 → 3). Tidak ada perubahan kontrak.
>
> 3.5: endpoint `GET /projects/{id}/readiness` hidup dengan hitung mundur WIB (`days_remaining_wib`, `deadline_label`), `deadline_state` (`on_track`/`close`/`overdue`), serta jumlah `penggugur_open`/`catatan_open` dan `readiness_score` dari run terbaru. `deadline_state` juga disertakan pada objek proyek dan baris `GET /projects` (kontrak 1.0.14, aditif). Waktu dibekukan lewat dependensi `get_now` agar uji deterministik: `backend/tests/test_readiness.py` (11 uji) menutup batas 7/1/0 hari, tenggat 31 Des 2026 23.59 WIB, proyek tanpa run, akses ditolak, dan 404. Status ✅ menunggu tinjauan TEGUH.
>
> 3.6: layar Persetujuan Sebelum Pengiriman `/projects/[projectId]/persetujuan` mengikuti render 18–21 dan 30: chip versi `v(n) → v(n+1)` dengan label format, dua kartu tahap, perbandingan lama/baru per temuan (setuju/edit/tolak lewat `Ubah Catatan` dengan aksi §6.11 `set_margin`, `set_font_family`, `set_font_size`, `set_line_spacing`, `normalize_citation_style`), kartu halaman pengesahan dengan modal unggah PDF 10 MB, ringkasan kesiapan dan keluaran, konfirmasi eksplisit Pengusul (Gerbang 1), serta otorisasi/penolakan Peninjau (Gerbang 2) melalui modal ringkasan. Integrasi 4.1 menambahkan panel diff revisi nyata dan unduhan DOCX tanpa menimpa draf asli. Mode demo memakai `?peran=pengusul|peninjau` dan `?skenario=pengusul|peninjau|terkirim|ditolak` dengan data sintetis; mode live membaca `GET /auth/me`, proyek, run, `GET /runs/{id}/approvals`, daftar/diff revisi §5.10, ringkasan referensi, lalu `POST /runs/{id}/gate1`, `POST /runs/{id}/gate2` ber-`Idempotency-Key`, dan `POST /projects/{id}/documents` (`kind=endorsement`). Backend kini menegakkan Gerbang 2 secara server: minimal satu pengesahan wajib ada dan alasan penolakan wajib non-kosong; penolakan karena prasyarat tidak terpenuhi tidak menulis approval, audit, atau perubahan status. Galat `400`/`403`/`409`/`422` diterjemahkan ke pesan tindak lanjut. Alasan penolakan tersimpan pada `approvals.note`; audit Gerbang 2 hanya memuat keputusan dan panjang catatan, bukan teks bebas. Kontrak 1.0.18 mencatat dua kode galat aditif. PR #35 sudah merge ke `main`, PR #36 sudah merge ke cabang 3.6, PR #38 membawa diff 4.1 ke `main`, dan PR #37 membawa pengetatan Gerbang 2 ke `main`. PR #39 membawa dua perbaikan review: audit menyimpan panjang catatan tanpa teks bebas, dan kontrak mencantumkan status `rejected`. `make check` hijau: backend 313 lulus dan 2 dilewati, frontend 184 lulus, lint, typecheck, dan build hijau. PR #39 sudah merge ke `main` pada commit `0779ff4` melalui merge manusia. Tinjauan TEGUH/APIP dikonfirmasi 17 Des 2026. Status ✅.
>
> 3.7: layar Riwayat `/projects/[projectId]/riwayat` dan perbandingan `/bandingkan` mengikuti render 22–25 dan 31. Backend menambah audit terpusat ber-whitelist metadata dan filter baca, endpoint `GET /projects/{id}/audit`, `GET /projects/{id}/artifacts`, `GET /artifacts/{id}/file`, `DELETE /projects/{id}`, lampiran PDF ReportLab landscape deterministik, retensi yang diperpanjang saat keputusan gerbang, serta penghapusan proyek bertahap termasuk checkpoint LangGraph. Frontend menampilkan kartu ringkasan (termasuk pengesah final dari audit `gate2.authorized`), linimasa versi dengan progres antarversi berbasis `findings.code`, pemantauan pustaka, jejak audit tanpa isi proposal, unduhan PDF/revisi, dialog hapus khusus pengusul, dan mode demo yang tidak memanggil API live untuk aksi unduh/hapus. Pengiriman paket kini idempoten: run `completed` tidak dikirimi surel atau artefak ganda (`ALREADY_SENT`). Kontrak 1.0.19 menambah kontrak Riwayat secara aditif dan menunggu tinjauan APIP/TEGUH. `make check` hijau: backend 329 lulus dan 2 dilewati, frontend 197 lulus, lint, typecheck, dan build hijau. Status 🔄 menunggu tinjauan APIP/TEGUH dan merge PR.

**Batas internal fase ini:** pembekuan fitur internal 30 Des 2026. Setelah tanggal itu hanya perbaikan cacat.

### Fase 4 — Perbaikan Tereksekusi, Kendali Manusia & Rilis (Minggu 4, 28 Des 2026–3 Jan 2027) · Status: ⬜

| No | Subfase | Jalur | Kriteria selesai | Pemilik | Pengerja | Status |
|---|---|---|---|---|---|---|
| 4.1 | Perbaikan tereksekusi & tampilan diff | B+F | `write_revision` menulis berkas versi baru tanpa menimpa asli (APIP); komponen diff v(n)→v(n+1) di layar (TEGUH, terhubung layar 3.6) | APIP + TEGUH | AI agent | 🔄 |
| 4.2 | Gerbang 1 | B | Pengusul menerima/menolak/menyunting per temuan; node dilarang menulis permanen sebelum `approvals` terisi (jeda LangGraph) | APIP | AI agent | ✅ |
| 4.3 | Gerbang 2 & pengiriman | B | Peninjau mengotorisasi; `send_package` mengirim ke kotak uji milik tim hanya setelah otorisasi | APIP | AI agent | ✅ |
| 4.4 | Memori antarversi | B | Unggah v1→v3: jumlah temuan menurun dan tercatat (terhubung subfase 3.4) | APIP | AI agent | ✅ |
| 4.5 | Pemantauan pascapengajuan | B | Penjadwal memanggil ulang `query_crossref`; peringatan tampil bila artikel kemudian ditarik | APIP | AI agent | ✅ |
| 4.6 | Deployment | L | Vercel (frontend) + Railway (backend) hidup; rute pratinjau baca-saja tanpa login untuk QR poster | TEGUH | AI + manusia | ⬜ |
| 4.7 | Pengujian menyeluruh | L | `make check` hijau; uji asap manual dari perangkat dan jaringan lain; perilaku gerbang tanpa persetujuan tertutup uji | Semua | AI + manusia | ⬜ |
| 4.8 | Proposal, poster, video | L | Video 90 d–3 mnt 720p satu take dengan alur wajib Bagian 12; proposal dan poster final | Anggota 3 & 4 | Manusia | ⬜ |

> 4.1: `write_revision` (deterministik, tanpa jaringan/model AI) menulis DOCX keluaran baru berlabel versi draf berikutnya dengan kunci penyimpanan dan `Document` baru; SHA-256 berkas asli diverifikasi sebelum dan sesudah, mode tulis eksklusif `xb`, dan PDF ditolak `UNSUPPORTED_FORMAT`. Empat aksi format diterapkan (`set_margin`, `set_font_family`, `set_font_size`, `set_line_spacing`); `normalize_citation_style` dan temuan tanpa proposal otomatis dicatat sebagai peringatan manual. Revisi idempoten per run dan `dry_run` hanya menghasilkan diff. Node `execute_revisions` memanggil alat ini setelah keputusan Gerbang 1 sah, mencatat event `tool_result` dan audit `revision.written` tanpa teks proposal, lalu membangun paket ZIP dan artifact sebelum Gerbang 2 menunggu. Migrasi `0008_eksekusi_revisi` menambah `runs.base_document_id`, `revisions.skipped_count`, dan `revisions.warnings_count`. Endpoint `GET /projects/{id}/revisions`, `GET /revisions/{id}/diff`, dan `GET /revisions/{id}/file` dijaga `ensure_project_access`. Gerbang 2 mengikat otorisasi pada artifact paket dan `send_package` menolak `POLICY_VIOLATION` bila SHA-256 berubah. Frontend menambah klien revisi, modul diff murni, panel diff responsif, dan tombol unduh berkas revisi di layar 3.6. Uji `backend/tests/test_write_revision.py` (8 uji) dan `frontend/src/lib/approvals/diff.test.ts` (5 uji) lulus; `make check` dan `git diff --check` hijau. Kontrak 1.0.17 aditif. PR #36 sudah merge ke `feat/gerbang-persetujuan-3-6`; PR #38 membawa perubahan 4.1 ke `main`. PR #37 dan PR #39 tidak mengubah perilaku 4.1; PR #39 menutup dua temuan review Gerbang 2. Status 🔄 perubahan sudah merge ke `main`, menunggu tinjauan formal APIP/TEGUH.
>
> 4.2: `GET /runs/{id}/approvals` dan `POST /runs/{id}/gate1` hidup dengan jeda LangGraph (`interrupt` di node `gate1_review`). Uji `backend/tests/test_gate1.py` (27 uji) membuktikan graf berhenti tanpa satu baris `approvals` pun, node `execute_revisions` menolak revisi tanpa keputusan sah, keputusan melanjutkan graf dari jeda, jalur tanpa temuan melewati gerbang dengan audit `gate1_skipped_no_findings`, kegagalan resume mengembalikan status ke `awaiting_gate1`, kiriman ulang tidak melewati Gerbang 2, dan seluruh keputusan `open` wajib lengkap sebelum status berubah. `make seed-demo` kini mengisi 8 temuan demo (3 penggugur, 5 catatan) agar layar 3.6 punya data nyata. `execute_revisions` masih berupa penjaga invarian; penulisan berkas versi baru adalah isi subfase 4.1. Tidak ada perubahan bentuk respons kontrak; yang dicatat hanya perilaku implementasi di `docs/KONTRAK_API.md` §5.9 dan §7.5.
>
> 4.3: `POST /runs/{id}/gate2` (otorisasi peninjau) dan `POST /runs/{id}/send` (kirim ulang) hidup; migrasi `0005_gerbang2` membuat tabel `revisions` dan `artifacts`. Graf kini berakhir `gate2_authorize → package_and_send → END`: tanpa baris `approvals` Gerbang 2, node kirim tidak jalan. `send_package` menerima penanda simbolis `"test"` dan memetakannya ke `EMAIL_TEST_RECIPIENTS`; alamat di luar allowlist ditolak `POLICY_VIOLATION`. Paket ZIP memuat proposal versi baru, diff, laporan kepatuhan, dan penafian, disimpan di `backend/.local/packages/` yang tidak ikut repo. Uji `backend/tests/test_gate2.py` (29 uji) dan `backend/tests/test_send_package.py` (6 uji) menutup jalur otorisasi, penolakan, upload pengesahan wajib, alasan penolakan wajib, kirim ulang pasca-gagal, dan kegagalan tanpa revisi. Kutipan audit diselaraskan dengan kontrak §8.5: `gate2.authorized`, `gate2.rejected`, `package.sent`. Metadata audit Gerbang 2 hanya memuat keputusan dan panjang catatan; teks alasan tidak masuk audit. Pengiriman berjalan di proses yang sama, sehingga respons `202` biasanya sudah `completed`; perilaku ini dicatat di `docs/KONTRAK_API.md` §5.9 dan §6.12. Kontrak 1.0.18 menambah pengetatan Gerbang 2 untuk 3.6.
>
> 4.5: migrasi `0006_monitoring` membuat `monitoring_jobs` dan `monitoring_alerts`; layanan `services/monitoring.py` menjadwalkan, menjalankan putaran, dan mencatat alert; endpoint `GET /projects/{id}/monitoring`, `POST /projects/{id}/monitoring/run-now`, `POST /monitoring-alerts/{id}/acknowledge`, dan `POST /references/{id}/reverify` hidup. Node `package_and_send` memindahkan proyek ke `submitted` dan menjadwalkan referensi `verified` sesuai kontrak §5.14. Putaran memanggil `query_crossref` dengan `force_refresh=true`; penarikan menjadi `problem` + alert `retraction` tanpa duplikat, sumber gagal menjadi alert `source_unavailable`, referensi tanpa DOI atau di luar retensi menonaktifkan job. Penjadwal latar hanya hidup bila `MONITORING_ENABLED=true`; demo memakai `run-now` yang berjalan sinkron dan mengembalikan angka sebenarnya. Uji `backend/tests/test_monitoring.py` (22 uji) deterministik memakai tape `fixtures/api/crossref/`, termasuk integrasi Gerbang 2 → proyek `submitted` → job terbentuk, penonaktifan job di luar retensi, dan audit `reference.reverified`. Kontrak naik ke 1.0.13 (aditif). Status ✅ (PR #28 merge).

### Fase 5 — Finalisasi (Minggu 5, 4–6 Jan 2027) · Status: ⬜

| No | Subfase | Jalur | Kriteria selesai | Pemilik | Pengerja | Status |
|---|---|---|---|---|---|---|
| 5.1 | Verifikasi tautan & akun demo | L | Tautan deployment, akun demo dua peran, dan seluruh tautan terverifikasi; QR poster aktif | Anggota 3 & 4 | Manusia | ⬜ |
| 5.2 | Daftar periksa privasi & lisensi | L | Seluruh daftar periksa privasi/keamanan `PONDASI_PROYEK.md` ✅; inventaris lisensi lengkap, tidak ada yang ditebak | Semua | Manusia | ⬜ |
| 5.3 | Surat orisinalitas | L | Surat Pernyataan Orisinalitas + deklarasi pemakaian AI (`docs/AI_USAGE.md`) siap | Anggota 3 & 4 | Manusia | ⬜ |
| 5.4 | Pengumpulan | L | Berkas dan tautan terkumpul sebelum 6 Januari 2027 pukul 23.59 WIB | Semua | Manusia | ⬜ |

---

## 3. Prioritas dan Urutan Pemotongan Lingkup

Tingkat prioritas (sumber: `PONDASI_PROYEK.md` §Rencana Pengerjaan):

| Tingkat | Isi | Perlakuan |
|---|---|---|
| Inti | Pengukuran berkas, pustaka aturan, lintas-cek sitasi, pemeriksaan angka, verifikasi Crossref & OpenAlex, kecocokan metadata, triase, perbaikan tereksekusi, dua gerbang persetujuan, memori versi | Wajib selesai |
| Pendukung | DOAJ sebagai sumber ketiga, pelacak tenggat, pemantauan pascapengajuan, ekspor laporan ber-tanggal | Setelah inti stabil |
| Roadmap | Mode institusi, matriks keterlacakan, peran ketiga, OCR | Tidak dibangun, cukup rancangan |

**Urutan pemotongan bila molor** (potong dari atas, satu langkah per keputusan tercatat di Log Keputusan):

1. Roadmap tidak pernah dibangun (sudah pasti).
2. Pendukung: ekspor laporan ber-tanggal → DOAJ (kembali ke rantai dua sumber) → pemantauan pascapengajuan (4.5) → pelacak tenggat (3.5).
3. Penyederhanaan Inti terakhir: batasi `write_revision` pada margin + jenis/ukuran huruf + spasi; sisanya jadi saran tanpa eksekusi.
4. **Tidak boleh dipotong dalam kondisi apa pun:** dua gerbang persetujuan (4.2, 4.3 — bobot kriteria 25 persen), status referensi tiga keadaan, penafian pada laporan, retensi 7 hari.
5. Batas pemotongan terakhir: 27 Des 2026 (akhir Fase 3). Setelah pembekuan internal 30 Des, hanya perbaikan cacat.
6. Jalur `F` tidak pernah dipotong seluruhnya: lima layar adalah syarat produk (Bagian 8.1). Yang dapat dipangkas hanya perhiasan visual, bukan layar atau alur.

---

## 4. Log Keputusan

| Tanggal | Keputusan | Alasan |
|---|---|---|
| 8 Des 2026 | Backend FastAPI + LangGraph; frontend Next.js (TypeScript) | Ekosistem pengolahan dokumen Python paling matang; jeda dan persetujuan bawaan LangGraph |
| 8 Des 2026 | `pdfplumber` + `python-docx`, bukan PyMuPDF | PyMuPDF berlisensi AGPL; menghindari kewajiban membuka kode di repositori publik |
| 8 Des 2026 | Garuda tidak dipakai sebagai sumber verifikasi | Tanpa API resmi; pengikisan melanggar ketentuan situs |
| 9 Des 2026 | Rantai verifikasi tiga sumber Crossref → OpenAlex → DOAJ | Menurunkan "kuning palsu" referensi lokal (target tolok ukur: ≥30 persen) |
| 10 Des 2026 | Pengelola paket Python `uv` + Makefile; titik masuk `app.main:app` | Menggantikan pip/venv dan `uvicorn main:app` pada dokumen lama (lihat `AGENTS.md` §2) |
| 11 Des 2026 | Pemotongan jadwal internal: pembekuan fitur 30 Des 2026 | Menyisakan waktu pengujian; tenggat resmi tetap 6 Jan 2027 23.59 WIB |
| 12 Des 2026 | `DESIGN.md` = sistem desain visual yang merujuk `referensi-ui/`; kontrak teknis dipindah ke `docs/KONTRAK_API.md` (Fase 1.2) | Menyelesaikan tumpang tindih peran dokumen; pointer di `AGENTS.md` §7 sudah disesuaikan |
| 12 Des 2026 | Model AI ditunda sampai ketentuan penyimpanan data penyedia diperiksa | Persyaratan privasi `AGENTS.md` §5; keputusan dijadwalkan pada Fase 1.3 |
| 12 Des 2026 | Struktur PLAN.md berupa Fase 1–5 dengan subfase `N.M` (35 subfase) | Unit kerja terkecil yang dilaporkan agent setiap sesi; nomor subfase dirujuk lintas bagian |
| 12 Des 2026 | Kolom jalur `B`/`F`/`L` pada setiap subfase + Peta Jalur Pengerjaan; nomor subfase tidak berubah | Menegaskan distribusi kerja: 19 backend/agen, 6 UI, 10 lintas — UI bukan pusat PLAN; judul fase sebelumnya ("+ 3 layar") menonjolkan UI dan menyesatkan |
| 12 Des 2026 | Kolom Pengerja (AI agent / AI + manusia / Manusia) pada setiap subfase; distribusi 24 / 3 / 8 | Menegaskan batas peran: AI menulis kode lewat review manusia (`AGENTS.md` §6, tanpa merge sendiri); kredensial, keputusan gerbang, interaksi responden, dan dokumen lomba selalu manusia; syarat lomba wajib mampu menjelaskan kode |
| 12 Des 2026 | Kontrak API 1.0.0: JWT, Supabase sebagai target DB dengan kode portabel, SSE untuk pelacakan run, 17 tabel, 12 alat | Menjadi acuan bersama backend dan frontend; perubahan kontrak wajib diberitahukan pada hari yang sama |
| 12 Des 2026 | Kontrak API 1.0.1: perbaikan audit internal dan review independen; 1.2 ditutup | Menambal transisi status proyek/run/temuan, autentikasi SSE, endpoint stream token/attempts/artifacts/share-links, kunci dedupe referensi, dan konsistensi payload; TEGUH menyetujui 1.0.0, perubahan 1.0.1 tidak memutus kompatibilitas |
| 12 Des 2026 | Penyedia model AI: NVIDIA NIM tahap gratis (`build.nvidia.com` API Catalog), model `NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4`, diakses lewat `LLM_BASE_URL`/`LLM_API_KEY`/`LLM_MODEL` | Gratis untuk pengembangan dan demo lomba; endpoint bergaya OpenAI sehingga `ReasoningProvider` dapat ditukar tanpa mengubah agen; menutup penundaan 12 Des pada Fase 1.3 |
| 12 Des 2026 | NVIDIA NIM tahap gratis hanya untuk data sintetis; proposal asli wajib lewat penyedia berbayar tanpa pelatihan (misalnya DeepSeek V4.1 Flash) sebelum rilis | NVIDIA API Trial ToS §3.3 mengumpulkan User Content dan Generated Content "to improve NVIDIA products and services, including AI models"; laman model menyatakan "Trial use only — do not submit personal or confidential data". Janji antarmuka "proposal Anda tidak dipakai untuk melatih model AI" hanya benar pada jalur berbayar, jadi jalur gratis ditandai `LLM_DATA_POLICY=synthetic_only` (dirinci di `docs/KONTRAK_API.md` §11) |
| 12 Des 2026 | 1.4 ditutup tanpa proteksi cabang `main`; kriteria diselaraskan dengan `AGENTS.md` §6 butir 5 (opsional-disarankan) | Remote terpasang, push pertama oleh pengguna, dan riwayat bebas rahasia sudah terverifikasi lewat GitHub API dan `git ls-remote`; proteksi tidak menahan 1.5. Risiko force push dicatat di §7, dan proteksi tetap dapat dinyalakan kapan saja tanpa mengubah kode |
| 12 Des 2026 | Fixtures sintetis dibangkitkan `scripts/generate_fixtures.py` dan diverifikasi `make seed`; `make seed` memuat katalog fixtures ke SQLite `fixtures/.seed/`, bukan ke 17 tabel produk | Skema produk baru dibuat pada Fase 2; katalog mencegah duplikasi model dan tetap memberi satu perintah seed yang berjalan. Berkas biner tidak diedit tangan, sehingga nilai margin/huruf/spasi diketahui persis untuk uji 2.1 |
| 12 Des 2026 | Panel pelacakan 2.6 memakai SSE lewat `fetch` streaming dengan `Authorization`, sambung ulang `after_seq`, fallback polling, dan mode demo sintetis; ETA serta angka rujukan hanya dari payload event | `EventSource` tidak dapat mengirim header otorisasi. ETA `progress.checked_refs`/`progress.total_refs` dan `duration_ms` adalah medan aditif yang wajib dipasok APIP; frontend tidak mengarang progres |
| 13 Des 2026 | Fase 1.6 selesai: uji coba sumber metadata Crossref + OpenAlex (tes deterministik tanpa jaringan), dokumentasi batas laju per mode dan meda penarikan `updated-by`/`update-to` di `docs/KONTRAK_API.md` | Mencapai kriteria selesai 1.6 |
| 13 Des 2026 | Fase 2.1 selesai: `measure_format` DOCX deterministik; 10 draf uji di `fixtures/drafts/format_cases/` dengan oracle di `fixtures/manifest.json`; `python-docx` MIT ditambahkan | Kriteria selesai 2.1; nilai tertulis di berkas dibandingkan langsung, bukan ditebak. Fixtures sintetis memperpanjang pola 1.5 dan dipakai juga oleh 2.3–2.5 |
| 13 Des 2026 | Nilai dominan per bagian dihitung dari bobot jumlah karakter, bukan jumlah paragraf; kontrak naik ke 1.0.3 dengan medan aditif `sections[].typography` dan `runs[].section_index` | Draf nyata mencampur ukuran judul dan ukuran badan. Modus per paragraf bisa salah saat judul sedikit tetapi menonjol; bobot karakter mengikuti teks yang dibaca. Tambahan bersifat aditif sehingga frontend lama tidak rusak |
| 13 Des 2026 | Fase 2.2 selesai: `measure_format` membaca PDF dengan `pdfplumber`; 6 draf uji di `fixtures/drafts/format_cases/`; seluruh aspek PDF bertanda `perkiraan` disertai anjuran DOCX; kontrak 1.0.4 | Kriteria selesai 2.2; PDF tidak menyimpan pengaturan bagian, jadi margin diukur dari kotak teks dan dilaporkan sebagai perkiraan, bukan ditebak sebagai nilai pasti |
| 13 Des 2026 | Bagian PDF dibentuk dari kelompok halaman berurutan berukuran sama; `runs[].paragraph_index` pada PDF berarti indeks baris teks | PDF tidak menyimpan nomor bagian seperti DOCX. Mengarang struktur paragraf akan menyesatkan peninjau, jadi yang dilaporkan adalah baris teks yang benar-benar ada |
| 13 Des 2026 | Fase 2.3 selesai: tabel `documents`, `rulesets`, `rules`; alat `build_checklist` menyimpan aturan per skema/lembaga/tahun; cache hit melewati ekstraksi; `force_refresh` menaikkan versi; panduan fiktif mendapat tabel aturan 18 baris; kontrak 1.0.6 | Kriteria selesai 2.3. Ekstraksi deterministik hanya dari tabel eksplisit; prosa tanpa tabel tidak ditebak. Jalur model disimpan sebagai `draft` dan menunggu tinjauan manusia |
| 13 Des 2026 | Tinjauan 2.3: pembacaan panduan pindah ke thread; `warnings` disimpan pada `rulesets`; `force_refresh` tidak mengarsipkan pustaka aktif bila penggantinya `draft`; cache mendahulukan `active`; indeks unik parsial satu versi aktif; enum memakai `CHECK`; urutan daftar memakai `institution` dan `id` sebagai pemecah seri | Mencegah hasil model yang belum ditinjau menggantikan pustaka sah dan mencegah peringatan ekstraksi hilang pada panggilan cache. Pemeriksaan kepemilikan dokumen panduan dan kunci versi saat balapan tetap menjadi risiko yang dicatat untuk subfase unggah 2.8 |
| 13 Des 2026 | Sisi backend 2.6 dibangun sebagai slice tracking penuh: FastAPI, empat tabel (`users`, `projects`, `runs`, `run_events`), login JWT HS256 + scrypt, daftar/SSE event, cancel, proyek, meta alat, seed demo; kontrak 1.0.5 menyetujui medan aditif | Panel live tidak bisa diuji tanpa endpoint dan penyimpanan event. Slice ini dipakai ulang Fase 3–4; tabel lain menyusul di subfasenya. SSE memeriksa ulang basis data saat antrean sepi supaya event dari proses replay/seed tetap sampai |
| 13 Des 2026 | Fase 2.4 selesai: `crosscheck_citations` membaca DOCX/PDF, memisahkan badan dan daftar pustaka, mencocokkan APA dengan `rapidfuzz` ambang 90 dan IEEE lewat label nomor; 5 draf uji memuat 20 entri pustaka; `apa`/`ieee`/`auto` deterministik; `rapidfuzz` MIT ditambahkan; kontrak 1.0.7 | Kriteria selesai 2.4. Dua arah diuji terpisah: kutipan tanpa rujukan dan rujukan tanpa kutipan. Tanpa heading pustaka seluruh kutipan menjadi tidak cocok, bukan ditebak |
| 13 Des 2026 | Fase 2.5 selesai: `check_numbers` memakai batas dari aturan ruleset (`MAX_BUDGET`, `DURATION_MONTHS`, `MAX_TEAM_MEMBERS`), membaca rupiah/juta, durasi antarbagian, anggota, dan judul label; 5 draf uji; medan aditif `budget_itemized_total`; kontrak 1.0.7 | Kriteria selesai 2.5. Nilai tidak ditemukan dilaporkan null tanpa temuan; `duration_limit_months` diperlakukan sebagai batas maksimum dan perbedaan antarbagian dilaporkan terpisah |
| 14 Des 2026 | Fase 3.1 selesai: `DoajClient`, rantai `verify_reference` Crossref → OpenAlex → DOAJ, penyimpanan `references`/`verification_attempts`, endpoint daftar/ringkasan/attempts, 20 referensi uji; kuning palsu turun 11 → 3 (73 persen) | Kriteria selesai 3.1. Uji memakai rekaman `fixtures/api/references/responses.json`; tanpa jaringan dan angka "palsu" tidak pernah dipakai |
| 14 Des 2026 | Skor `authors` memakai nama keluarga kandidat; referensi ber-DOI yang ditemukan tetapi metadata tidak cocok langsung `review` tanpa lanjut sumber lain | Format `Keluarga, Inisial` pada Crossref membuat perbandingan token naif salah. Identitas yang tidak cocok adalah temuan, bukan alasan mencari sumber yang lebih longgar (kasus 3.2) |
| 14 Des 2026 | Kolom `references.raw_hash` ditambahkan sebagai kunci dedupe aditif; `POST /references/{id}/reverify` ditunda ke subfase 4.5 | Kontrak hanya menyebut sha256 teks tanpa kolom penyimpan; hash perlu disimpan agar indeks unik berjalan. Endpoint reverify butuh job runner yang belum ada |
| 14 Des 2026 | `make seed-demo` mengisi enam referensi demo; `GET /projects` kini mengisi `reference_summary` dan `retracted_count` (kontrak 1.0.10) | Ringkasan yang tadinya "Belum diperiksa" sekarang berasal dari tabel `references`, bukan nilai karangan frontend |
| 14 Des 2026 | Fase 3.2 selesai: tiga referensi uji mismatch (`ref-10` Crossref, `ref-20` OpenAlex, `ref-21` DOAJ) berakhir `review` dengan skor medan di bawah ambang; benchmark 3.1 tetap 20 referensi; seed demo menghitung skor mismatch dari kandidat fixture | Kriteria selesai 3.2. Identitas yang ditemukan tetapi tidak cocok adalah temuan, bukan alasan mencari sumber yang lebih longgar. `ref-21` ditambahkan agar jalur DOAJ juga terbukti, tanpa mengubah angka benchmark 3.1 |
| 14 Des 2026 | Frontend 2.8 selesai dan diuji tanpa jaringan: `/projects/new` mengikuti render 12/28, satu tombol menjalankan `POST /projects` → consent → unggah panduan (opsional) → draf `v1` → `POST /runs`; proyek yang sudah dibuat dipakai ulang bila unggahan gagal; kontrak 1.0.11 (aditif) menambah `citation_style`, `rulesets.deadline_at`/`deadline_label`, dan panduan opsional saat ruleset aktif | Kriteria selesai 2.8 pada sisi frontend. Backend `POST /projects`, `/consent`, `/documents`, `/runs` belum ada, jadi status 🔄 dan proyek tidak dibuat ganda saat percobaan ulang. Tenggat tidak dikarang: tanpa `rulesets.deadline_at` tombol diblokir dan pengguna diarahkan melengkapi pustaka aturan. Klaim "tidak dipakai melatih model AI" tidak diulang pada formulir karena hanya benar pada `LLM_DATA_POLICY=no_training` (penyedia saat ini `synthetic_only`); footer bersama tidak diubah pada subfase ini |
| 14 Des 2026 | Fase 3.3 selesai: deteksi penarikan `updated-by` dan `update-to` Crossref, `is_retracted` OpenAlex; label "Ditarik oleh penerbit" merah; retraction_note dari penerbit; uji Crossref update-to, OpenAlex retraction, 23 kasus referensi (20 benchmark + 2 penarikan + 1 mismatch DOAJ) | Kriteria selesai 3.3. Parser Crossref sudah baca kedua medan; rantai propagasi `problem` status + note; frontend label pakai `STATUS_LABELS.PROBLEM` = "Ditarik oleh penerbit"; fixture tambahan `ref-22` (update-to) dan `ref-23` (OpenAlex retraction); `make check` hijau. |
| 14 Des 2026 | Fase 3.4 selesai: node `triage_and_score` memisahkan penggugur/catatan, hitung readiness_score (100 - 20*penggugur - 5*catatan), update `runs` table; state types `AgentState`, `FindingDraft`; uji deterministik 7 test (count, clamp, persist via API) | Kriteria selesai 3.4. Rumus §9.1 terimplementasi; node update `plan` step status; `persist_triage_scores` update DB via session_factory; `make check` hijau. |
| 15 Des 2026 | Navigasi utama dipindah dari top bar ke rail vertikal kiri yang dapat disusutkan (`272px` terbuka, `72px` susut); keadaan disimpan di `localStorage`, drawer off-canvas di bawah `1024px`, `DESIGN.md` §Layout diperbarui | Permintaan pemilik produk untuk memaksimalkan ruang kerja audit dan menjaga navigasi tetap terlihat saat membaca temuan; seluruh layar memakai shell yang sama sehingga perubahan satu kali berlaku konsisten. Rail mengikuti token yang ada, tanpa warna atau bayangan baru |
| 15 Des 2026 | Fase 4.2 selesai: tabel `findings`, `approvals`, `audit_log`, dan `idempotency_keys` (migrasi `0004_gerbang1`); graf LangGraph `gate1_review` memakai `interrupt()` dan node `execute_revisions` menolak revisi tanpa keputusan sah; validasi `edited_payload` per §6.11; endpoint `GET /runs/{id}/approvals` dan `POST /runs/{id}/gate1`; 21 uji deterministik | Kriteria selesai 4.2. Keputusan manusia ditulis dalam satu transaksi bersama status run, sedangkan graf hanya membaca status domain sehingga proses baru tetap dapat melanjutkan. `edited_payload` dinormalkan agar `write_revision` menerima bentuk baku. `idempotency_keys` adalah tabel internal di luar 17 tabel kontrak |
| 15 Des 2026 | Checkpointer graf untuk 4.2 memakai `InMemorySaver` dalam proses; `langgraph-checkpoint-postgres` dipasang pada subfase 4.6 sebelum demo | Keputusan manusia dan status run tersimpan di tabel domain, jadi jeda tetap dapat dilanjutkan setelah proses mati tanpa bergantung pada tabel internal checkpointer. Saver PostgreSQL menuntut DSN Supabase nyata yang belum tersedia di mesin pengembangan; memasangnya sekarang berarti memberi kredensial lebih awal |
| 15 Des 2026 | Fase 4.3 selesai: `POST /runs/{id}/gate2` dan `POST /runs/{id}/send`; graf berakhir `gate2_authorize → package_and_send → END`; `send_package` menerima penanda `"test"` dan memetakannya ke `EMAIL_TEST_RECIPIENTS`; migrasi `0005_gerbang2` (`revisions`, `artifacts`); audit diselaraskan ke `gate2.authorized`/`gate2.rejected`/`package.sent` | Kriteria selesai 4.3. Sebelumnya graf berhenti di `gate2_authorize` sehingga paket tidak pernah dikirim; node kirim dijaga `_gate2_authorized` agar tidak ada jalur lewat otorisasi. Kontrak §6.12 menyebut `recipient: "test"` sebagai penanda simbolis, jadi alat harus memetakannya, bukan menolaknya. Audit mengikuti nama di §8.5 agar laporan dan uji memakai istilah yang sama. Pengiriman berjalan sinkron dalam proses; respons `202` mencerminkan status akhir sebenarnya. Tidak ada bentuk respons baru yang memutus frontend; yang dicatat adalah perilaku implementasi di `docs/KONTRAK_API.md` §5.9 dan §6.12 |
| 15 Des 2026 | Fase 4.5 selesai: tabel `monitoring_jobs`/`monitoring_alerts` (migrasi `0006_monitoring`), layanan `services/monitoring.py`, endpoint `GET /projects/{id}/monitoring`, `run-now`, `acknowledge`, dan `POST /references/{id}/reverify`; node `package_and_send` memindahkan proyek ke `submitted` lalu menjadwalkan referensi `verified` (kontrak 1.0.13) | Kriteria selesai 4.5. Penjadwal memanggil ulang `query_crossref` dengan `force_refresh=true` sesuai §6.13; penarikan menjadi `problem` + alert `retraction`, sumber gagal menjadi alert `source_unavailable` tanpa mengubah status, dan referensi tanpa DOI atau di luar retensi menonaktifkan job. Alert tidak berulang selama belum diakui. Penjadwal latar mati secara bawaan (`MONITORING_ENABLED=false`) agar uji deterministik dan demo memakai `run-now` yang sinkron. `reverify` yang ditunda 3.1 kini tersedia lewat antrean yang sama; tidak ada gerbang baru karena pemantauan baca-saja |
| 15 Des 2026 | Fase 4.4 selesai: layanan `version_memory` + `GET /projects/{id}/runs` (kontrak 1.0.12) dengan `finding_codes`/`fixed_codes`; `persist_triage_scores` menandai temuan run sebelumnya `fixed` dalam transaksi skor | Kriteria selesai 4.4. Progres memakai `findings.code` seperti bunyi §5.11, sehingga kode yang sama dianggap isu yang sama. Penandaan `fixed` ditempelkan pada penyimpanan skor 3.4 karena di situlah run baru selesai ditriase; tidak ada hook pipeline lain yang tersedia. `finding_codes`/`fixed_codes` aditif agar frontend menampilkan "kode yang sudah hilang" tanpa N panggilan `GET /runs/{id}/findings`. Urutan `created_at` menurun mengikuti §1.5 dan render Riwayat 22 |
| 15 Des 2026 | Fase 3.5 selesai: endpoint `GET /projects/{id}/readiness` memakai `days_remaining_wib`/`deadline_label`/`deadline_state` dan `penggugur_open`/`catatan_open` run terbaru; `deadline_state` ditambahkan ke objek proyek dan baris `GET /projects`; dependensi `get_now` dapat ditimpa uji; kontrak 1.0.14 (aditif) | Kriteria selesai 3.5. Hitung mundur hanya dihitung backend dengan zona WIB; `deadline_state` memakai batas > 7, 1–7, ≤ 0 hari sesuai §9.2. Waktu dibekukan pada uji agar tidak bergantung jam mesin dan tidak memakai `sleep`. Proyek tanpa run melaporkan nol/null dan status `draft`, bukan nilai karangan |
| 15 Des 2026 | Fase 2.8 backend selesai: endpoint `POST /projects`, `/consent`, `/documents`, `/runs`, `GET /projects/{id}/documents`, dan `GET /documents/{id}/file`; migrasi `0007_buat_proyek` menambah `projects.citation_style` dan `rulesets.deadline_at`; unggah memakai `python-multipart` (Apache-2.0), validasi ekstensi + magic bytes, idempotensi, dedupe SHA-256, dan penyimpanan lokal; `GET /rulesets` memuat `deadline_at`/`deadline_label` (kontrak 1.0.11 sudah tersedia); 25 uji deterministik tanpa jaringan | Melengkapi alur Buat Proyek 2.8 yang sudah tersedia di frontend tanpa mengubah kontrak 1.0.14. Berkas asli tidak pernah ditimpa, data hanya disimpan setelah persetujuan eksplisit, dan `LLM_DATA_POLICY=synthetic_only` tetap menutup unggahan. Retensi proyek diperpanjang pada unggah dan mulai run sesuai §4.5 |
| 15 Des 2026 | Subfase wawancara & persetujuan responden dihapus dari PLAN.md; jumlah subfase menjadi 34 (jalur L 9, distribusi manusia 7) | Keputusan pemilik produk: wawancara responden tidak diperlukan dalam lingkup proyek. Penomoran subfase lain tidak diubah |
| 16 Des 2026 | Fase 4.5 ditutup ✅ setelah PR #28 merge; uji ditambah untuk penonaktifan job di luar retensi dan audit `reference.reverified` (22 uji pemantauan) | Melengkapi bukti dua perilaku yang sudah dinomori PLAN dan kontrak §5.8/§6.13; tidak ada perubahan perilaku maupun kontrak |
| 16 Des 2026 | Frontend 3.6 Gerbang Persetujuan selesai di cabang `feat/gerbang-persetujuan-3-6`: layar `/projects/[projectId]/persetujuan` dengan perbandingan per temuan, suntingan §6.11, unggah pengesahan PDF, Gerbang 1 pengusul, Gerbang 2 peninjau, mode demo `?peran`/`?skenario`, 46 uji deterministik baru (total 179), dan catatan kontrak 1.0.16 aditif | Kriteria selesai 3.6. Keputusan per temuan hanya dapat diubah Pengusul sebelum Gerbang 1 disimpan; otorisasi Gerbang 2 hanya untuk peninjau yang ditugaskan dan mensyaratkan Gerbang 1 tersimpan serta pengesahan terunggah; konfirmasi berupa kotak centang eksplisit yang tidak tercentang otomatis. Backend tetap penentu akhir izin dan tidak ada jalur UI yang menulis permanen atau mengirim sebelum persetujuan tercatat. Diff live memakai `findings` + `revisions_preview` dari `GET /runs/{id}/approvals` dan jujur saat daftar temuan tidak dikirim pada Gerbang 2, karena endpoint temuan/diff §5.7/§5.10 belum tersedia di backend |
| 16 Des 2026 | `normalize_citation_style` belum dijalankan otomatis oleh `write_revision`; dicatat sebagai peringatan manual dan ditambah `skipped_count`/`warnings_count` pada `revisions` | Penyeragaman gaya sitasi menyentuh konteks teks dan sitasi yang belum punya aturan aman deterministik; menebak perubahan berisiko mengubah isi proposal. Empat aksi format lain diterapkan penuh. Pengguna diberi tahu lewat `warnings` dan `diff` tetap jujur |
| 16 Des 2026 | Subfase 4.1 selesai di cabang `feat/perbaikan-tereksekusi-4-1` (berbasis `origin/feat/gerbang-persetujuan-3-6`): `write_revision`, endpoint revisi §5.10, paket nyata sebelum Gerbang 2, pengikatan hash/artifact, dan integrasi diff di layar 3.6 | Kriteria selesai 4.1. Berkas asli tidak pernah ditimpa dan diverifikasi SHA-256; hanya pemilik/peninjau ditugaskan yang membaca revisi; paket dibangun sebelum otorisasi sehingga peninjau mengotorisasi hash nyata. `clean` menyembunyikan teks proposal dari event/audit. Layar 3.6 belum ditandai selesai karena menunggu tinjauan TEGUH dan merge PR #35 |
| 16 Des 2026 | Fase 3.6 diketatkan pada PR #37: backend Gerbang 2 mewajibkan dokumen pengesahan dan alasan penolakan non-kosong, frontend memetakan galat baru, dan kontrak naik ke 1.0.18 | Validasi frontend bukan batas keamanan. Peninjau yang memanggil API langsung sebelumnya bisa melewati pemeriksaan pengesahan; backend harus menolak sebelum menulis approval atau audit. PR #38 terpisah membawa diff 4.1 ke `main` |
| 17 Des 2026 | Review pascamerge PR #37 ditutup pada PR #39: metadata audit Gerbang 2 hanya memuat `decision` dan `note_length`, alasan tetap pada `approvals.note`, dan kontrak menambahkan status respons `rejected` | Teks bebas pada `audit_log.metadata_` dapat memuat isi proposal. Audit tidak boleh menyimpan proposal; cukup panjang catatan untuk jejak audit. Status respons `rejected` sebelumnya salah karena backend sudah mengembalikannya |
| 17 Des 2026 | Fase 3.6 ditutup ✅ setelah PR #39 merge ke `main` pada commit `0779ff4` dan tinjauan TEGUH/APIP | Kriteria 3.6 terpenuhi: keputusan per temuan, diff versi, unggah pengesahan, Gerbang 1, Gerbang 2, penanganan galat, perbaikan audit PR #39, dan `make check` hijau; Fase 3 tetap 🔄 karena 3.7 belum selesai |

### 4.1 Ketentuan Data Penyedia Model AI (Fase 1.3)

Dibaca dan dicatat 12 Des 2026 oleh APIP sebelum penyedia dipakai.

| Butir | Isi |
|---|---|
| Penyedia | NVIDIA Corporation, NVIDIA API Catalog (`https://build.nvidia.com`), tahap *trial*/gratis |
| Model | `NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4` |
| Dokumen | NVIDIA API Trial Terms of Service, `https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf` (§1.4, §2.3, §2.4, §2.6, §3.3); NVIDIA Privacy Policy, `https://www.nvidia.com/en-us/about-nvidia/privacy-policy`. Diakses 12 Des 2026 |
| Pelatihan model | Ya. §3.3(iv): User Content dan Generated Content dikumpulkan "to improve NVIDIA products and services, including AI models", tanpa mengidentifikasi pengguna tertentu. Log dipakai untuk keamanan, penipuan, dan penyalahgunaan, lalu dibagikan ke penyedia pihak ketiga |
| Masa retensi | §2.3: tidak menyimpan User Content atau Generated Content setelah sesi API berakhir. Pengecualian §2.4: pada layanan tertentu tanpa langganan, User Content disimpan 30 hari dan Generated Content 90 hari. §3.3 tetap mengizinkan log keamanan dan penyalahgunaan. Laman model tidak menyebut masa retensi khusus |
| Kegunaan produksi | §1.4: tanpa langganan, API Service hanya untuk "internal testing and evaluation purposes, not in production" |
| Data terlarang | §2.6(a): User Content tidak boleh memuat informasi rahasia atau data sensitif terkendali. Laman model: "Trial use only — do not submit personal or confidential data" |
| Akibat pada produk | Jalur gratis tidak boleh memproses proposal asli. Janji "proposal Anda tidak dipakai untuk melatih model AI" hanya dipenuhi penyedia berbayar |
| Rencana rilis | Sebelum dipakai data asli, ganti ke penyedia berbayar tanpa pelatihan (misalnya DeepSeek V4.1 Flash: $0.10 per 1M token masukan, $0.42 per 1M token keluaran, zero-retention, tanpa pelatihan menurut `https://opencode.ai/docs/console/models/`) atau server Ollama lokal |
| Penanda teknis | `LLM_DATA_POLICY`: `synthetic_only` menutup endpoint unggah (data sintetis lewat `make seed`); `no_training` untuk penyedia berbayar |

---

## 5. Definition of Done (per pull request)

- `make check` hijau (ruff, pytest, ESLint, tsc, build frontend).
- Perilaku baru punya uji; perbaikan galat punya uji yang gagal sebelum perbaikan.
- Pemeriksaan deterministik murni: tanpa jaringan, tanpa model AI; layanan luar memakai rekaman `fixtures/`.
- Tanpa rahasia pada perubahan maupun riwayat; tanpa isi proposal di log.
- Kontrak tidak berubah, atau berubah di `docs/KONTRAK_API.md` dan diberitahukan ke frontend pada hari yang sama.
- Temuan baru memuat halaman bukti dan `confidence`; teks antarmuka memakai bahasa indikasi.
- Alur demo utama tetap berjalan; lisensi dependensi baru dicatat; `docs/AI_USAGE.md` terisi.
- Pull request ditinjau dan di-merge manusia sesuai jalur (APIP/TEGUH); agent tidak pernah merge sendiri.
- Status subfase dan jalur terkait pada §2 diperbarui.
- Hasil kerja sudah didorong ke GitHub (aturan `AGENTS.md` §6 Sinkronisasi GitHub).

---

## 6. Sinkronisasi GitHub per Fase

Diperbarui agent setiap kali push menyentuh sebuah fase. Prosedur push dan checklist manual pengguna ada di `AGENTS.md` §6 Sinkronisasi GitHub.

| Fase | Cabang / PR utama | Commit terakhir (SHA) | Tanggal push | Status | Aksi manual pengguna tersisa |
|---|---|---|---|---|---|
| Fase 1 (dokumen root) | `main` | `9f259a0` | 12 Des 2026 | ✅ tersinkron | — |
| Fase 1 (kontrak API) | `main` | `9f259a0` | 12 Des 2026 | ✅ 1.0.2 tersinkron | Beri tahu TEGUH: kode galat baru `DATA_POLICY_RESTRICTED` |
| Fase 1 (keputusan model AI, 1.3) | `main` | `9f259a0` | 12 Des 2026 | ✅ tersinkron | — |
| Fase 1 (setup repo, 1.4) | `main` | `9f259a0` | 12 Des 2026 | ✅ remote + push + riwayat bersih; proteksi cabang opsional belum aktif | Nyalakan proteksi cabang bila diinginkan (§7) |
| Fase 1 (data dummy, 1.5) | `main` | `1c30ea6` | 12 Des 2026 | ✅ tersinkron | — |
| Fase 1 (uji coba sumber metadata, 1.6) | `main` (PR #2) | `c97fb95` | 13 Des 2026 | ✅ tersinkron (PR #2 merge) | — |
| Fase 2 (panel pelacakan, 2.6) | `feat/panel-pelacakan-agen-2-6` | `5de4f77` | 12 Des 2026 | ✅ frontend tersinkron di `main` | — |
| Fase 2 (backend panel pelacakan, 2.6) | `feat/api-pelacakan-agen-2-6` (PR #7) | `fe966a3` (merge) | 13 Des 2026 | ✅ tersinkron (PR #7 merge); uji asap panel live lolos | — |
| Fase 2 (Beranda, 2.7) | `feat/beranda-2-7` (PR #16) | `8d09695` (merge `d709e45`) | 13 Des 2026 | ✅ tersinkron (PR #16 merge) | — |
| Fase 2 (penyesuaian visual Beranda, 2.7) | `feat/beranda-samakan-desain` (PR #18) | `29546ce` | 14 Des 2026 | ✅ tersinkron, menunggu tinjauan visual TEGUH dan merge | Tinjauan visual render 07–11 dan 27 oleh TEGUH |
| Fase 2 (pengukuran format DOCX, 2.1) | `feat/ukur-format-docx-2-1` (PR #4) | `851d90d` (merge `793cf85`) | 13 Des 2026 | ✅ tersinkron (PR #4 merge) | Beri tahu TEGUH: kontrak 1.0.3 aditif (`sections[].typography`, `runs[].section_index`) |
| Fase 2 (pengukuran format PDF, 2.2) | `feat/ukur-format-pdf-2-2` (PR #5) | `c58662c` (merge) | 13 Des 2026 | ✅ tersinkron (PR #5 merge) | — |
| Fase 2 (pustaka aturan, 2.3) | `feat/pustaka-aturan-2-3` (PR #10) | `76acc82` (merge) | 13 Des 2026 | ✅ tersinkron (PR #10 merge) | — |
| Fase 2 (pemeriksaan inti, 2.4–2.5) | `feat/pemeriksaan-sitasi-angka-2-4-2-5` (PR #12) | `4932152` (merge) | 13 Des 2026 | ✅ tersinkron (PR #12 merge) | — |
| Fase 2 (perbaikan uji determinisme sitasi) | `fix/uji-determinisme-sitasi` (PR #13) | `c5c13c0` (merge) | 13 Des 2026 | ✅ tersinkron (PR #13 merge) | — |
| Fase 3 (verifikasi referensi, 3.1) | `feat/rantai-fallback-3-1` (PR #19) | `cadd86a` (merge `271f783`) | 14 Des 2026 | ✅ tersinkron (PR #19 merge) | Beri tahu TEGUH: kontrak 1.0.10 aditif (referensi + ringkasan proyek); `POST /references/{id}/reverify` ditunda ke 4.5 |
| Fase 3 (kecocokan metadata, 3.2) | `feat/kecocokan-metadata-3-2` (PR #20) | `bcb92e8` | 14 Des 2026 | 🔄 tersinkron, menunggu tinjauan APIP | — |
| Fase 2 (Buat Proyek, 2.8) | `feat/buat-proyek-2-8` (PR #22) | `eef51f7` (merge; termasuk `249e154`) | 14 Des 2026 | ✅ tersinkron (PR #22 merge) | TEGUH: tinjauan visual render 12/28; backend API tersedia lewat PR #30 |
| Fase 2 (backend Buat Proyek, 2.8) | `feat/api-buat-proyek-2-8` (PR #30) | `e6ce4da` | 15 Des 2026 | 🔄 tersinkron, menunggu tinjauan APIP dan merge | APIP: tinjauan endpoint proyek/consent/dokumen/run, migrasi `0007_buat_proyek`, gerbang `LLM_DATA_POLICY`, dan retensi; TEGUH: tinjauan visual render 12/28 |
| Fase 2 (navigasi vertikal) | `feat/navigasi-vertikal` | `a76eee5` | 15 Des 2026 | 🔄 tersinkron, menunggu tinjauan TEGUH | Tinjauan visual rail terbuka/susut dan drawer 390px; merge oleh manusia |
| Fase 3 (status penarikan, 3.3) | `feat/status-penarikan-3-3` (PR #21) | `bf04675` | 14 Des 2026 | 🔄 tersinkron, menunggu tinjauan APIP | — |
| Fase 3 (triase skor, 3.4) | `feat/triase-skor-3-4` (PR #23) | `3c38810` | 14 Des 2026 | 🔄 tersinkron, menunggu tinjauan APIP | — |
| Fase 4 (perbaikan + deployment) | — | — | — | ⬜ | — |
| Fase 4 (Gerbang 1, 4.2) | `feat/gerbang-1-4-2` (PR #24) | `8680451` | 15 Des 2026 | 🔄 tersinkron, menunggu tinjauan APIP | APIP: tinjauan gerbang dan migrasi `0004_gerbang1`; TEGUH: pakai 8 temuan demo (`make seed-demo`) di layar 3.6; saver PostgreSQL menunggu DSN Supabase pada 4.6 |
| Fase 4 (Gerbang 2, 4.3) | `feat/gerbang-2-pengiriman-4-3` (PR #26) | `e9cb6d6` (merge `5b552dd`) | 15 Des 2026 | ✅ tersinkron (PR #26 merge) | APIP: tinjauan migrasi `0005_gerbang2`; TEGUH: layar gerbang 2 belum memakai endpoint `POST /runs/{id}/send` (hanya kirim ulang) |
| Fase 4 (memori antarversi, 4.4) | `feat/memori-antarversi-4-4` (PR #27) | `c989993` | 15 Des 2026 | 🔄 tersinkron, menunggu tinjauan APIP | TEGUH: kontrak 1.0.12 aditif — `GET /projects/{id}/runs` kini memuat `finding_codes` dan `fixed_codes` untuk layar Riwayat 3.7 |
| Fase 4 (pemantauan pascapengajuan, 4.5) | `feat/pemantauan-pascapengajuan-4-5` (PR #28) | `f672d15` (merge `343bb5b`) | 15 Des 2026 | ✅ tersinkron (PR #28 merge); uji ditambah 16 Des 2026 | TEGUH: kontrak 1.0.13 aditif — endpoint `GET /projects/{id}/monitoring`, `run-now`, `acknowledge`, `POST /references/{id}/reverify`, dan proyek berpindah `submitted` setelah kirim |
| Fase 4 (uji pemantauan 4.5) | `test/lengkapi-uji-pemantauan-4-5` (PR #34) | `6722376` | 16 Des 2026 | 🔄 tersinkron, menunggu tinjauan APIP dan merge | APIP: tinjauan uji retensi dan audit `reference.reverified`; merge oleh manusia |
| Fase 3 (pelacak tenggat, 3.5) | `feat/pelacak-tenggat-3-5` | `17be66d` | 15 Des 2026 | 🔄 tersinkron, menunggu tinjauan TEGUH | TEGUH: kontrak 1.0.14 aditif (`deadline_state` pada proyek dan daftar; endpoint `GET /projects/{id}/readiness`); beri tahu frontend pada hari yang sama |
| Penghapusan subfase wawancara responden | `docs/centang-wawancara-responden-1-7` (PR #31) | `5643f4d` | 15 Des 2026 | 🔄 tersinkron, menunggu merge | — |
| Fase 2 (Ruang Kerja, 2.9) | `feat/ruang-kerja-2-9` (PR #33) | `a9cf35c` | 15 Des 2026 | 🔄 tersinkron (kode; dokumen menyusul di cabang yang sama), menunggu tinjauan TEGUH dan merge | TEGUH: tinjauan visual render 14–17 dan 29; APIP: endpoint `GET /runs/{run_id}/findings` dan `GET /findings/{finding_id}` §5.7 belum tersedia (live sementara fallback ringkasan persetujuan); kontrak 1.0.15 aditif telah dicatat dan diberitahukan |
| Fase 3 (Gerbang Persetujuan, 3.6) | `fix/gerbang-persetujuan-3-6` (PR #39) | `423380d` (merge `0779ff4`) | 17 Des 2026 | ✅ tersinkron (PR #39 merge; tinjauan TEGUH/APIP selesai 17 Des 2026) | — |
| Fase 4 (eksekusi revisi, 4.1) | `feat/perbaikan-tereksekusi-4-1` (PR #36; dibawa PR #38) | `695c3a6` | 16 Des 2026 | 🔄 perubahan sudah merge ke `main` melalui PR #38; menunggu tinjauan formal APIP/TEGUH | APIP: tinjauan migrasi `0008_eksekusi_revisi`, `write_revision`, endpoint revisi, dan pengikatan paket Gerbang 2; TEGUH: tinjauan panel diff dan tombol unduh di layar 3.6 |
| Fase 3 (Riwayat, 3.7) | `feat/riwayat-versi-3-7` (PR #41; lanjutan PR #42) | `51079e1` | 17 Des 2026 | 🔄 tersinkron, menunggu tinjauan APIP/TEGUH dan merge | APIP: tinjauan backend audit/artifact/lampiran PDF/hapus proyek/retensi dan idempotensi pengiriman; TEGUH: tinjauan visual render 22–25/31 dan alur frontend |

---

## 7. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Batas laju Crossref/OpenAlex/DOAJ | Verifikasi melambat atau ditolak | Antrean + cache + `CROSSREF_MAILTO`/`OPENALEX_MAILTO`, jeda adaptif; uji coba di Fase 1.6 |
| Pengukuran PDF hanya perkiraan | Temuan format PDF kurang dapat dipercaya | Label `confidence` perkiraan (Fase 2.2), arahkan pengguna ke DOCX, ambang toleransi |
| Model AI belum ditentukan | Fase 1.3 terhambat di bagian penalaran agen | Kerjakan pemeriksaan deterministik lebih dulu; keputusan penyedia di Fase 1.3 dengan cek ketentuan data |
| Progres molor | Fitur inti tidak tuntas | Urutan pemotongan §3; keputusan potong dicatat di Log Keputusan |
| Anggota 3 & 4 belum bernama | Fase 4.8 dan 5.1–5.3 tanpa pemilik jelas | Nama ditetapkan sebelum akhir Fase 1 di `PONDASI_PROYEK.md` §Rencana Pengerjaan |
| Setup GitHub belum selesai | Hasil sesi tidak tersinkron | Agent menampilkan Checklist Manual `AGENTS.md` §6 dan menyimpan kerja sebagai commit lokal |
| Cabang `main` tanpa proteksi | Force push atau hapus cabang menghapus riwayat | Dilarang keras `AGENTS.md` §6; commit kecil dan push rutin; aktifkan proteksi cabang kapan saja lewat Settings → Branches atau API GitHub |
| Jalur B dan F bergantung kontrak | Frontend menunggu backend, atau sebaliknya | Kontrak dikunci di Fase 1.2 (`docs/KONTRAK_API.md`); perubahan kontrak wajib diberitahukan hari yang sama (Definition of Done) |
| Subfase campuran tertunda bagian manusia | AI selesai tapi subfase tidak bisa ditandai ✅ | Bagian manusia pada 4.6 dan 4.7 dijadwalkan bersamaan; agent menandai 🔄 dengan catatan bagian manusia yang tersisa |
