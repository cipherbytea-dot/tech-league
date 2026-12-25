## 1. Project Overview

Telisik adalah aplikasi web yang memeriksa proposal terhadap panduan resmi, lalu memverifikasi daftar pustaka ke sumber metadata terbuka. Agen bekerja memakai alat dan menjalankan pemeriksaan sampai selesai. Persetujuan Final diputuskan otomatis atas nama pemilik proyek dengan jejak audit `auto`; revisi selalu berkas baru dan berkas asli tidak pernah diubah.

Pelanggan utama satu: peneliti pemula yang menyiapkan satu proposal penelitian pemula.

Lima fitur utama dan dua belas alat adalah angka kanonik. Menambah fitur berarti mengubah lingkup, dan itu butuh keputusan tercatat di Revisi_PLAN.md (PLAN.md hanya dokumen referensi).

| Lapisan | Teknologi |
|---|---|
| Backend | FastAPI, Python 3.11 |
| Frontend | Next.js dengan React, Node.js 20 LTS, TypeScript |
| Basis data | PostgreSQL 15 melalui Supabase |
| Orkestrasi agen | LangGraph dengan checkpointer PostgreSQL |
| Pengolahan dokumen | pdfplumber untuk PDF, python-docx untuk DOCX |
| Pencocokan teks | rapidfuzz |
| Pemeriksa gaya dan uji | ruff, pytest, ESLint, tsc |
| Deployment | Vercel untuk frontend, Railway untuk backend |

Struktur repositori, satu repo dengan dua aplikasi:

```
telisik/
  AGENTS.md              aturan kerja dan perintah (acuan utama agent)
  PLAN.md                dokumen referensi historis: jadwal, fase & subfase, log keputusan, pemotongan lingkup
  Revisi_PLAN.md         acuan perbaikan aktif: subfase, status, log keputusan baru
  DESIGN.md              sistem desain antarmuka (acuan visual), merujuk referensi-ui/
  README.md              ringkasan untuk juri (bukan acuan utama agent)
  PONDASI_PROYEK.md      blueprint dan strategi kompetisi
  backend/
    app/
      main.py            titik masuk FastAPI
      api/               endpoint per sumber daya
      agent/             graf LangGraph, node, state
      tools/             dua belas alat, satu berkas per alat
      services/          klien Crossref, OpenAlex, DOAJ, surel
      db/                model dan migrasi
    tests/
    pyproject.toml
    .env.example
  frontend/
    src/app/             lima layar
    src/components/      komponen bersama
    src/lib/             klien API, tipe dari kontrak, logika bantu
    package.json
    .env.example
  referensi-ui/          32 render desain antarmuka resmi (25 desktop, 7 seluler 390px)
  fixtures/              data dummy buatan tim dan rekaman respons API
  docs/                  dokumen pendukung, termasuk docs/KONTRAK_API.md
  Makefile
```

Batas waktu yang memengaruhi pekerjaan: tenggat 6 Januari 2027 pukul 23.59 WIB. Setelah itu kode, arsitektur, dan fitur inti dibekukan.

## 2. Build and Test Commands

Jalankan dari root. Semua perintah di bawah adalah perintah sebenarnya, bukan gambaran.

```bash
make setup      # uv sync di backend, npm ci di frontend
make dev        # backend port 8000, frontend port 3000
make check      # ruff, pytest, ESLint, tsc, build frontend
make test       # pytest saja
make fmt        # ruff format dan ESLint --fix
make migrate    # alembic upgrade head
make seed       # muat data dummy dari fixtures/
```

Backend manual:

```bash
cd backend
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv run uvicorn app.main:app --reload --port 8000
```

Frontend manual:

```bash
cd frontend
npm ci
npm run lint
npx tsc --noEmit
npm run build
npm run dev
```

Hal yang tidak obvious dan sering salah:

- Pengelola paket Python adalah `uv`, bukan pip dan venv. Jangan membuat virtualenv manual. Bila `uv` belum terpasang, cadangannya `pip install -r requirements.txt`.
- Titik masuk backend adalah `app.main:app`. Perintah `uvicorn main:app` pada dokumen lama sudah tidak berlaku.
- Migrasi memakai Alembic. Jangan mengubah skema lewat perintah SQL manual.
- Variabel frontend yang dipakai di peramban wajib berawalan `NEXT_PUBLIC_`. Tanpa awalan itu, nilainya tidak terbaca dan galatnya terlihat seperti masalah jaringan.
- Sebelum menyalahkan kode, pastikan `.env` sudah disalin dari `.env.example` di kedua aplikasi.

## 3. Code Style and Conventions

Targetnya kode bersih, mudah dibaca orang lain, dan tetap berkualitas produksi. Keterbacaan mengalahkan kecerdikan.

### Aturan umum yang tidak dijaga linter

- Nama mengungkapkan maksud. Fungsi memakai kata kerja, variabel memakai kata benda. Hindari singkatan selain yang sudah baku di proyek ini.
- Satu fungsi satu tanggung jawab, maksimal 40 baris. Bila lebih, pecah.
- Kedalaman bersarang maksimal 3. Pakai klausa penjaga dan return awal, bukan `if` bertumpuk.
- Tanpa angka ajaib. Beri nama konstanta, misalnya `MAX_UPLOAD_MB`, bukan `10` di tengah logika.
- Komentar menjelaskan mengapa, bukan apa. Kode sudah menjelaskan apa.
- Tanpa kode yang dikomentari. Hapus saja, riwayat git menyimpannya.
- Tanpa `TODO` tanpa pemilik dan tenggat.
- Abstraksi dibuat setelah tiga pemakaian serupa, bukan sebelumnya.
- Tanpa state global tersembunyi. Klien layanan luar disuntik sebagai argumen supaya bisa diuji.

### Backend, Python

- Anotasi tipe pada semua fungsi publik. Hindari `Any`; bila terpaksa, beri komentar alasan.
- Docstring singkat pada fungsi publik berisi maksud, bukan mengulang kode.
- Tangkap pengecualian spesifik. Jangan `except` kosong, jangan menelan galat diam-diam.
- Panggilan layanan luar wajib punya batas waktu, coba ulang terbatas, lalu kembalikan status gagal. Jangan menghentikan seluruh alur karena satu referensi gagal.
- Fungsi pemeriksaan deterministik harus murni: tanpa jaringan, tanpa panggilan model AI.
- Satu alat satu berkas di `app/tools/`, nama berkas sama dengan nama alat.
- Log terstruktur tanpa isi proposal dan tanpa data pribadi.

### Frontend, TypeScript

- Tipe permintaan dan respons diturunkan dari kontrak di `docs/KONTRAK_API.md`, tidak ditulis ulang manual.
- Komponen maksimal 120 baris. Logika bisnis tinggal di `src/lib/`, bukan di komponen.
- Tanpa `fetch` langsung di komponen. Pakai lapisan klien di `src/lib/`.
- Props bertipe eksplisit, hindari `any`.
- Implementasi lima layar mengikuti `referensi-ui/`: komposisi, warna, tipografi, dan komponen sesuai `DESIGN.md`. Kecocokan visual diukur terhadap gambar render, bukan selera.
- Tiga status referensi memakai satu komponen badge yang sama di semua layar.
- Teks antarmuka memakai bahasa indikasi, bukan vonis.

### Konvensi agen produk

Nama alat memakai kata kerja snake_case. Dua belas nama kanonik:

```
read_document          measure_format         build_checklist
check_compliance       crosscheck_citations   check_numbers
query_crossref         query_openalex         query_doaj
find_replacement       write_revision         send_package
```

Parameter dan keluaran tiap alat ada di `docs/KONTRAK_API.md`. Menambah alat baru berarti mencatatnya di `docs/KONTRAK_API.md`, mendaftarkannya pada graf, dan menampilkannya di panel alat agar terlihat pada video.

State agen minimal memuat: `project_id`, `goal`, `ruleset_id`, `draft_format`, `rules`, `measurements`, `findings`, `references`, `plan`, `proposals`, `approvals`, `artifacts`, `audit`.

Setiap temuan wajib punya tiga medan:

| Medan | Nilai yang diizinkan |
|---|---|
| `severity` | penggugur, catatan |
| `evidence` | halaman panduan dan halaman draf |
| `confidence` | pasti, perkiraan, model |

Status referensi hanya tiga: `verified` hijau, `review` kuning, `problem` merah. Tidak ditemukan bukan berarti palsu.

Persetujuan Final diputuskan otomatis oleh agen atas nama pemilik proyek. Node `final_approval` menulis baris `approvals` (keputusan `accept`), audit `final_approval.decided` ber-metadata `auto: true`, dan tidak memakai `interrupt` atau event `gate`. Node dilarang menulis permanen atau mengirim sebelum `final_approval_complete` bernilai benar. Tanpa temuan, audit `final_approval_skipped_no_findings` dicatat dan paket tetap dikirim. Endpoint manual, enum `awaiting_approval`, dan jalur resume dipertahankan untuk run warisan.

### Jebakan yang sudah pernah terjadi

| Jebakan | Jalan keluar |
|---|---|
| Batas laju Crossref berbeda untuk satu DOI dan untuk pencarian | Antrean terpisah, sertakan `CROSSREF_MAILTO`, cache hasil |
| Artikel ditarik tidak punya penanda khusus | Periksa medan `updated-by` dan `update-to` pada respons Crossref |
| Margin DOCX ada di pengaturan bagian, bukan paragraf | Baca per bagian dokumen, jangan merata-rata seluruh teks |
| Margin dan huruf pada PDF hanya perkiraan | Tandai `confidence` perkiraan, arahkan pengguna ke DOCX |
| Hitung mundur tenggat memakai UTC padahal tenggat WIB | Tetapkan zona waktu WIB pada semua hitung mundur |
| Layanan surel mode uji membatasi penerima | Pakai kotak uji milik tim, catat batasannya di `docs/KONTRAK_API.md` |

Tambahkan satu baris di tabel ini setiap kali kesalahan yang sama terulang.

## 4. Testing Instructions

Menjalankan:

```bash
make test                                    # seluruh uji backend
cd backend && uv run pytest -q               # sama, langsung
uv run pytest tests/test_measure_format.py -q            # satu berkas
uv run pytest -k "margin and docx" -q                    # berdasarkan nama
uv run pytest --lf -q                                    # hanya yang gagal terakhir
```

Menulis uji:

- Berkas `tests/test_<modul>.py`, fungsi `test_<kondisi>_<hasil_diharapkan>`.
- Pola susun, jalankan, periksa. Satu perilaku per uji.
- Pemeriksaan deterministik wajib punya uji dan tidak boleh menyentuh jaringan atau model AI. Ini bagian yang paling mudah diuji dan paling mahal kalau salah.
- Layanan luar selalu memakai rekaman respons JSON di `fixtures/`. Jangan memanggil Crossref, OpenAlex, atau DOAJ dari dalam uji.
- Pengukuran DOCX diuji terhadap berkas contoh yang nilainya sudah diketahui, bukan terhadap hasil tafsiran.
- Tanpa `sleep` dan tanpa nilai acak. Waktu dibekukan untuk uji hitung mundur tenggat.
- Setiap perbaikan galat diberi satu uji yang gagal sebelum perbaikan dan lulus sesudahnya.

Yang wajib tertutup uji sebelum pull request: pengukuran format, lintas-cek sitasi dua arah, pemeriksaan angka, kecocokan metadata referensi, perilaku Persetujuan Final otomatis, dan invarian `APPROVAL_REQUIRED` saat keputusan belum lengkap.

Uji antarmuka otomatis bersifat pendukung, bukan syarat. Uji asap manual dari perangkat dan jaringan lain tetap wajib sebelum pengumpulan.

## 5. Security Considerations

### Jangan disentuh

| Jangan | Alasan |
|---|---|
| Menghapus pemeriksaan kelengkapan Persetujuan Final atau memalsukan keputusan otomatis | Kriteria wajib lomba, bobot 25 persen; otomatisasi hanya lewat layanan otomatis dengan aktor pemilik dan audit `auto` |
| Menimpa berkas asli pengguna | Versi baru selalu berkas terpisah |
| Mengubah kontrak antarmuka secara sepihak | Frontend bekerja paralel berdasarkan kontrak itu |
| Menambah fitur di luar tingkat inti tanpa keputusan di Revisi_PLAN.md | Lingkup dilindungi supaya selesai sebelum tenggat |
| Memakai PyMuPDF atau pustaka berlisensi AGPL | Membawa kewajiban membuka kode pada repositori publik |
| Menambah dependensi tanpa mencatat lisensinya | Inventaris lisensi wajib untuk pitch deck Final |
| Menyimpan kunci API, kata sandi, atau token di kode maupun riwayat commit | Repositori berstatus publik |
| Memakai proposal asli milik orang lain di fixtures, log, atau demo | Data pribadi wajib sintetis atau ada izin tertulis |
| Menulis isi proposal ke log atau pesan galat | Kerahasiaan dan perlindungan data pribadi |
| Memvonis dengan kata plagiat, palsu, atau dijamin lolos | Keputusan itu wewenang lembaga berwenang |
| Mengikis data situs tanpa antarmuka resmi, misalnya Garuda | Berpotensi melanggar ketentuan situs |
| Membanjiri layanan luar tanpa antrean, cache, dan jeda | Batas laju berlaku per detik |
| Mengubah kode setelah 6 Januari 2027 pukul 23.59 WIB | Karya dibekukan, hanya perawatan yang diizinkan |
| Memesan pengerjaan logika inti ke pihak luar berbayar | Dilarang lomba, sanksi diskualifikasi |

### Data dan privasi

- Fixtures hanya berisi data buatan tim atau data terbuka dengan atribusi.
- Berkas unggahan terisolasi per pengguna. Satu pengguna tidak boleh membuka berkas pengguna lain.
- Persetujuan pemrosesan data wajib eksplisit, kotak centang tidak boleh tercentang otomatis.
- Masa simpan berlaku dan penghapusan otomatis harus benar-benar berjalan, bukan hanya tertulis.
- Jejak audit mencatat siapa menyetujui apa dan kapan, tanpa isi proposal.
- Ketentuan penyimpanan data penyedia model AI wajib dibaca sebelum model dipasang, dan hasilnya dicatat.
- Setiap laporan memuat penafian bahwa hasil ini alat bantu pemeriksaan awal, bukan keputusan resmi.

### Rahasia

- Nilai asli hanya di `.env` yang tidak ikut di-commit. Yang boleh masuk repo hanya `.env.example` berisi nama variabel dan contoh nilai palsu.
- Sebelum commit, periksa apakah ada kunci yang ikut terbawa, termasuk pada riwayat.
- Bila sebuah kunci pernah ter-commit, anggap bocor dan ganti, jangan hanya menghapus barisnya.

## 6. Commit and PR Guidelines

Cabang:

```
feat/ukur-margin-docx
fix/antasian-crossref-429
docs/perbarui-kontrak
chore/naikkan-versi-ruff
```

Commit memakai awalan `feat`, `fix`, `docs`, `chore`, `test`, `refactor`, diikuti kalimat ringkas berbahasa Indonesia. Contoh: `feat: ukur margin docx per bagian dokumen`.

Satu commit satu maksud. Jangan mencampur perapian gaya dengan perubahan perilaku, karena itu menyulitkan peninjauan.

Daftar periksa sebelum pull request:

- [ ] `make check` hijau
- [ ] Ada uji baru untuk perilaku baru, dan uji gagal sebelum perbaikan untuk perbaikan galat
- [ ] Tidak ada rahasia pada perubahan maupun riwayat
- [ ] Kontrak tidak berubah, atau sudah diubah di `docs/KONTRAK_API.md` dan diberitahukan ke frontend pada hari yang sama
- [ ] Temuan baru menyertakan halaman bukti dan tingkat keyakinan
- [ ] Alur demo utama tetap berjalan
- [ ] Lisensi dependensi baru dicatat
- [ ] Pemakaian asisten AI dicatat pada `docs/AI_USAGE.md`
- [ ] Status fase dan subfase terkait di Revisi_PLAN.md diperbarui

Peninjau: APIP untuk backend dan agen, TEGUH untuk frontend dan antarmuka. Perubahan yang menyentuh alur demo perlu persetujuan penjaminan mutu dari Anggota 3 atau 4. Tidak ada commit langsung ke `main`.

Kepemilikan kode: jangan menerima kode yang tidak bisa Anda jelaskan. Semua anggota yang tampil pada Final wajib mampu menjelaskan kode, alur fitur, arsitektur, dan logika agen. Asisten AI dipakai untuk curah gagasan, dokumentasi, penelusuran galat, dan perapian, dan pemakaiannya wajib dideklarasikan.

### Sinkronisasi GitHub

Setiap sesi coding harus berakhir dengan hasil kerja yang sudah ada di GitHub. Commit lokal saja dianggap pekerjaan belum selesai.

Alur wajib agent pada setiap sesi:

1. `git pull --ff-only` sebelum mulai.
2. Kerja di cabang sesuai konvensi di atas, commit kecil satu maksud.
3. Push cabang setiap selesai satu maksud dan sebelum sesi berakhir: `git push -u origin <cabang>`.
4. Verifikasi push: `git ls-remote origin <cabang>` (atau `gh pr view` bila PR ada), bandingkan SHA lokal dengan remote.
5. Bila PR baru: buat lewat `gh pr create` dengan deskripsi ringkas yang menautkan subfase Revisi_PLAN.md.
6. Tutup sesi dengan laporan status memakai format di bawah ini, dan perbarui status subfase serta tabel Sinkronisasi GitHub pada Revisi_PLAN.md bila subfase tersentuh.

Bila push gagal (remote belum diatur, kredensial tidak tersedia, atau jaringan): commit lokal agar kerja tidak hilang, jangan mencoba mengakali autentikasi, lalu tampilkan Checklist Manual kepada pengguna dan berhenti sampai pengguna menyelesaikannya.

Checklist Manual (dikerjakan pengguna sekali di awal proyek; hanya pengguna yang bisa melakukannya karena menyangkut kredensial):

1. Buat repositori GitHub kosong bernama `telisik` (publik, sesuai ketentuan lomba).
2. Atur remote: `git remote add origin git@github.com:<user>/telisik.git` (atau URL HTTPS).
3. Siapkan autentikasi push: kunci SSH (`ssh-keygen`, lalu daftarkan di GitHub) atau Personal Access Token dengan hak repo, atau `gh auth login`.
4. Push pertama cabang `main` dilakukan pengguna sendiri: `git push -u origin main`.
5. Aktifkan proteksi cabang `main` agar perubahan hanya masuk lewat pull request (opsional, disarankan).

Dilarang selama sinkronisasi: force push, menulis ulang riwayat cabang publik, mem-push ke repositori milik orang lain, dan menaruh kredensial di perintah, berkas, atau pesan commit.

Laporan akhir sesi (tempel di akhir jawaban agent):

```
Status sinkronisasi GitHub
| Cabang | Commit terakhir (SHA) | Didorong | PR | Aksi manual tersisa |
|---|---|---|---|---|
| feat/ukur-margin-docx | a1b2c3d | ya | #12 | tidak ada |
```

## 7. Pointer ke Dokumen Lebih Dalam

Buka hanya yang relevan dengan tugas saat ini.

| Path | Buka saat |
|---|---|
| `AGENTS.md` | berkas ini; aturan kerja, perintah, konvensi, dan sinkronisasi GitHub |
| `PLAN.md` | dokumen referensi historis: jadwal, pemilik, fase & subfase, log keputusan, pemotongan lingkup |
| `Revisi_PLAN.md` | acuan perbaikan aktif: subfase, status, log keputusan baru, pemotongan lingkup |
| `DESIGN.md` | butuh sistem desain antarmuka: token warna, tipografi, komponen, dan acuan visual 32 layar di `referensi-ui/` |
| `docs/KONTRAK_API.md` | butuh arsitektur, skema basis data, kontrak antarmuka, dan parameter dua belas alat (dibuat pada Minggu 1; sampai berkas itu ada, keputusan kontrak dicatat di Revisi_PLAN.md log keputusan) |
| `PONDASI_PROYEK.md` | akan mengubah lingkup, fitur, atau menyangkut alasan dan bobot penilaian |
| `README.md` | menyusun sembilan komponen wajib untuk juri; bukan acuan utama agent |
| `backend/.env.example`, `frontend/.env.example` | butuh daftar variabel lingkungan |
| `fixtures/` | butuh data dummy atau rekaman respons layanan luar |
| `docs/AI_USAGE.md` | mencatat pemakaian asisten AI untuk deklarasi |
| `docs/DEMO_SCRIPT.md` | menyusun atau merekam video demonstrasi |
