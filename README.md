# Telisik

Asisten Kepatuhan dan Keaslian Proposal Hibah berbasis AI Agent.

Telisik membantu peneliti pemula memeriksa proposal hibah mereka terhadap panduan resmi. Sistem membaca panduan, membangun daftar periksa, memindai draf proposal, memverifikasi keaslian setiap daftar pustaka melalui Crossref, mengecek apakah ada referensi yang sudah ditarik, lalu menyiapkan perbaikan. Sistem berhenti dan meminta persetujuan manusia sebelum menyimpan versi final atau mengirimkannya.

Telisik bukan chatbot. Ia bekerja melalui alat, bertindak berdasarkan data, dan tidak pernah mengambil keputusan kritis tanpa izin manusia.

---

## Daftar Isi

1. Tentang Proyek
2. Mengapa Ide Ini Dipilih
3. Masalah yang Diselesaikan
4. Key Feature
5. Pemenuhan Kriteria Teknis AI Agent
6. Tech Stack
7. System Prerequisites
8. Variabel Lingkungan
9. Getting Started
10. Usage Example
11. Demo Credential
12. Alur Kerja Sistem
13. Rencana Pengerjaan dan Pembagian Peran
14. Lisensi dan Acknowledgments

---

## Tentang Proyek

| Atribut | Nilai |
|---|---|
| Nama Proyek | Telisik |
| Cabang Lomba | Tech League 2026, Software Development Competition |
| Penyelenggara | Google Developer Group on Campus IPB University |
| Bentuk Produk | Aplikasi web |
| Periode Pengerjaan | 7 Desember 2026 sampai 6 Januari 2027 |
| Tenggat Pengumpulan | 6 Januari 2027 pukul 23.59 WIB |
| Pelanggan Utama | Peneliti pemula, yaitu dosen muda atau mahasiswa pascasarjana yang menyiapkan satu proposal hibah penelitian pemula |

---

## Mengapa Ide Ini Dipilih

Setiap keputusan desain Telisik ditelusuri kembali ke pasal terkait dalam Guidebook Tech League 2026 agar skor penilaian juri maksimal.

### Kesesuaian dengan Tema

Tema kompetisi adalah "Agentic Era: Human-AI Collaboration in the Digital Economy" sebagaimana tercantum pada guidebook Bagian 3. Tema ini menuntut agar AI dipandang sebagai mitra kerja, bukan pengganti manusia, dengan pembagian peran jelas, proses transparan, dan kendali tetap di tangan manusia.

Telisik memenuhi tema ini melalui empat cara:

| Aspek Tema | Implementasi Telisik |
|---|---|
| AI sebagai mitra kerja | Sistem melakukan pemeriksaan repetitif yang melelahkan, seperti membaca panduan tebal dan memverifikasi daftar pustaka satu per satu |
| Pembagian peran jelas | Sistem memeriksa dan menyiapkan usulan. Manusia memutuskan dan mengeksekusi |
| Proses transparan | Setiap langkah agen terlihat di layar, meliputi apa yang dibaca, apa yang dicek, dan apa yang ditemukan |
| Kendali di tangan manusia | Tidak ada berkas yang disimpan atau dikirim tanpa persetujuan eksplisit pengguna |

### Pemetaan terhadap Kriteria Penilaian Preliminary

Guidebook Bab 11 (hal.23) menetapkan enam kriteria penilaian dengan total bobot 100 persen. Berikut strategi Telisik untuk masing-masing kriteria:

| Kriteria | Bobot | Strategi Telisik |
|---|---|---|
| Implementasi Agen AI dan Kolaborasi Manusia | 25 persen | Delapan alat mencakup keempat kategori tool calling. Dua gerbang persetujuan dapat diuji langsung oleh juri pada deployment |
| Fungsionalitas dan Kualitas Teknis Produk | 20 persen | Empat fitur inti yang benar-benar berfungsi, sesuai batas 3 sampai 5 fitur utama pada ketentuan proposal (Bab 09, hal. 14) |
| Identifikasi Masalah dan Nilai Solusi | 20 persen | Satu masalah utama dan satu pelanggan utama, sesuai FAQ guidebook (Bab 16, hal. 26) |
| Arsitektur Sistem dan Rekayasa Teknis | 15 persen | Pemilihan Crossref karena gratis, stabil, dan hasilnya dapat diverifikasi langsung oleh juri |
| Rancangan UI/UX dan Visual Poster | 10 persen | Lima layar inti yang sederhana dan konsisten dengan tiga status warna |
| Potensi Dampak dan Keberlanjutan | 10 persen | Tolok ukur terukur dan roadmap pengembangan pascakompetisi |

### Kesesuaian dengan Ketentuan Produk

Guidebook Bab 09, bagian Bentuk Produk yang Diterima (hal. 12), menetapkan bahwa produk harus berupa aplikasi web, mobile, atau desktop yang memiliki antarmuka pengguna dan logika backend, bukan model AI mentah atau command-line prompt.

Telisik berbentuk aplikasi web dengan antarmuka pengguna di sisi depan dan logika agen AI di sisi belakang. Bukan baris perintah. Bukan model mentah.

### Kesesuaian dengan Ketentuan Orisinalitas

Guidebook menetapkan bahwa seluruh fitur agen AI harus dibangun atau dikembangkan secara signifikan selama periode kompetisi 7 Desember 2026 sampai 6 Januari 2027 (Bab 09, hal. 19), data pribadi orang lain harus menggunakan data sintetis atau fiktif, dan penggunaan alat bantu AI wajib dideklarasikan (Bab 07, Ketentuan Karya, hal. 10).

Telisik memenuhi ketiga ketentuan ini. Seluruh data demo bersifat sintetis atau data terbuka. Nama peneliti, alamat surel, dan institusi dalam demo seluruhnya fiktif. Penggunaan alat bantu AI akan dideklarasikan pada Surat Pernyataan Orisinalitas.

---

## Masalah yang Diselesaikan

### Masalah Utama

Proposal hibah riset sering gugur di tahap seleksi administrasi bukan karena substansi penelitian lemah, melainkan karena hal-hal yang sebenarnya bisa diperiksa secara sistematis:

1. Ketidakpatuhan format. Contoh: panduan menetapkan maksimal 20 halaman, draf penulis 22 halaman.
2. Bagian wajib terlewat. Contoh: panduan mewajibkan bagian Rencana Luaran, draf tidak memuatnya.
3. Gaya sitasi tidak konsisten. Contoh: sebagian referensi memakai gaya APA, sebagian IEEE.
4. Daftar pustaka fiktif. AI generatif kadang mengarang judul jurnal yang terdengar meyakinkan tetapi tidak pernah ada.
5. Daftar pustaka sudah ditarik. Sebuah artikel bisa ditarik oleh penerbit setelah terbit karena data keliru atau manipulatif, tetapi masih beredar dan terlihat resmi.

Masalah nomor lima jarang disadari peneliti. Mengutip artikel yang sudah ditarik berarti membangun penelitian di atas fondasi yang sudah dinyatakan tidak sahih.

### Bukti Pendukung

Sesuai guidebook Bab 09, bagian Latar Belakang Masalah (hal. 14), yang mewajibkan bukti pendukung:

| Jenis Bukti | Sumber |
|---|---|
| Panduan hibah resmi yang mencantumkan syarat administrasi | Dokumen publik lembaga pemberi hibah |
| Wawancara singkat peneliti pemula | 5 sampai 10 orang, dilakukan sendiri oleh tim sebagai data primer |
| Uji coba manual | 10 draf dummy untuk menghitung pelanggaran format yang terlewat pemeriksaan manual |
| Data penarikan artikel | Crossref dan Retraction Watch, data terbuka yang dapat dikutip |

### Batasan Ruang Lingkup

Sesuai guidebook Bab 09, bagian Latar Belakang Masalah (hal. 14), yang mewajibkan batasan ruang lingkup masalah:

- Hanya memeriksa satu skema hibah per proyek
- Hanya bahasa Indonesia
- Hanya satu gaya sitasi per pemeriksaan
- Tidak menilai kelayakan ilmiah substansi penelitian
- Tidak mendukung PDF hasil pindai berupa gambar murni

---

## Key Feature

Telisik memiliki empat fitur utama sesuai guidebook Bab 09, bagian Solusi yang Ditawarkan (hal. 14), yang mensyaratkan 3 sampai 5 fitur utama.

### Fitur 1: Ekstraksi Panduan Menjadi Daftar Periksa

Sistem membaca dokumen panduan hibah yang diunggah pengguna, lalu mengubahnya menjadi aturan-aturan terstruktur yang bisa diuji secara otomatis. Contoh aturan hasil ekstraksi: maksimal 20 halaman, harus ada bagian Rencana Luaran, gaya sitasi IEEE, margin 3 sentimeter di semua sisi.

### Fitur 2: Pemindaian Kepatuhan Draf

Sistem membaca draf proposal pengguna dan mencocokkannya dengan setiap aturan dari daftar periksa. Hasilnya berupa laporan yang menunjukkan aturan mana yang terpenuhi, aturan mana yang dilanggar, dan di bagian mana pelanggaran terjadi.

### Fitur 3: Verifikasi Keaslian dan Status Referensi

Sistem mengambil setiap entri daftar pustaka dari draf, lalu memeriksanya ke Crossref. Tiga kemungkinan hasil:

| Status | Arti | Tampilan |
|---|---|---|
| Terverifikasi | Ditemukan di Crossref, data cocok | Hijau |
| Perlu Ditinjau | Tidak ditemukan di Crossref, belum tentu palsu | Kuning |
| Bermasalah | Ditemukan, tetapi sudah ditarik | Merah |

Pembedaan tiga status ini penting. Crossref tidak mencakup semua literatur di dunia. Buku, prosiding kecil, dan jurnal lokal Indonesia banyak yang tidak terdaftar. Tidak ditemukan bukan berarti palsu. Sistem tidak boleh memvonis, hanya manusia yang boleh memutuskan.

### Fitur 4: Penyiapan Perbaikan dan Paket Pengajuan

Untuk setiap temuan, sistem menyiapkan usulan perbaikan berupa artikel pengganti untuk referensi yang bermasalah, kerangka untuk bagian yang terlewat, dan koreksi format. Semua usulan disajikan untuk disetujui atau ditolak satu per satu. Setelah disetujui, sistem menyimpan versi baru sebagai berkas terpisah tanpa pernah menimpa berkas asli, lalu menyiapkan paket pengiriman.

### Keunggulan Dibanding Solusi Eksisting

Sesuai guidebook Bab 09, bagian Solusi yang Ditawarkan (hal. 14), yang mewajibkan perbandingan dengan solusi eksisting:

| Alat yang Sudah Ada | Yang Bisa Dilakukan | Yang Tidak Bisa Dilakukan |
|---|---|---|
| ChatGPT atau AI generatif biasa | Membaca PDF dan memberi saran teks | Tidak memeriksa ke sumber resmi secara terprogram, tidak menyimpan riwayat, tidak mengeksekusi pengiriman, dan bisa mengarang referensi |
| Zotero atau Mendeley | Menyimpan dan merapikan referensi | Tidak memeriksa kepatuhan proposal terhadap panduan hibah |
| Pemeriksa kemiripan teks | Mengecek kesamaan antar dokumen | Tidak peduli format panduan atau keaslian referensi |
| Pemeriksaan manual oleh manusia | Semuanya, jika teliti | Lambat, melelahkan, tidak konsisten, dan rentan kelelahan mata |

Celah yang diisi Telisik: belum ada alat yang menggabungkan pemeriksaan aturan panduan, verifikasi keaslian dan status penarikan pustaka, serta eksekusi pengiriman dengan persetujuan manusia, dalam satu alur kerja terpadu.

---

## Pemenuhan Kriteria Teknis AI Agent

Guidebook Bab 05 (hal. 6) menetapkan empat kriteria teknis wajib. Berikut pemenuhan Telisik untuk masing-masing kriteria.

### Kriteria 1: Beyond Text Generation (Bagian 3.1)

Sistem bukan sekadar antarmuka tanya-jawab yang hanya mengembalikan teks tanpa memicu proses komputasi atau aksi sistem lanjutan.

Pemenuhan: Telisik membaca berkas PDF, membangun daftar periksa terstruktur, memanggil layanan Crossref, menulis berkas versi baru ke penyimpanan, memperbarui status di basis data, dan mengirim surel. Ini semua adalah aksi komputasi nyata, bukan sekadar menghasilkan teks balasan.

### Kriteria 2: Tool Calling / Action Execution (Bagian 3.2)

Agen AI harus dapat berinteraksi dengan lingkungan secara terprogram. Guidebook menyebutkan empat contoh, yaitu memanggil API internal atau eksternal, melakukan kueri basis data, membaca atau menulis berkas, dan memicu webhook layanan pihak ketiga.

Telisik memiliki delapan alat yang mencakup keempat kategori tersebut:

| Alat | Fungsi | Kategori Guidebook |
|---|---|---|
| Pembaca dokumen | Mengubah PDF menjadi teks | Membaca berkas |
| Pembuat daftar periksa | Mengubah panduan menjadi aturan terstruktur | Proses internal |
| Pemeriksa aturan | Membandingkan draf dengan aturan | Proses internal |
| Penanya Crossref | Verifikasi artikel di Crossref | Memanggil API eksternal |
| Pemeriksa penarikan | Cek status retracted artikel | Memanggil API eksternal |
| Pencari pengganti | Cari artikel pengganti yang setara | Memanggil API eksternal |
| Penyimpan versi | Tulis berkas baru tanpa menimpa | Kueri basis data dan menulis berkas |
| Pengirim paket | Kirim surel berisi berkas final melalui layanan email API pihak ketiga | Memicu kayanan pihak ketiga |

### Kriteria 3: Reasoning & Task Decomposition (Bagian 3.3)

Agen harus dapat menerima instruksi tingkat tinggi, memecahnya menjadi tahapan kerja, dan mengeksekusinya secara berurutan atau adaptif.

Pemenuhan: Pengguna cukup menulis satu kalimat tujuan. Dari kalimat itu, sistem menyusun sendiri urutan kerja berikut:

1. Baca panduan, ubah jadi daftar periksa
2. Baca draf proposal
3. Cocokkan draf dengan daftar periksa
4. Ambil semua daftar pustaka
5. Verifikasi satu per satu ke Crossref
6. Cek status penarikan tiap referensi
7. Cari pengganti untuk yang bermasalah
8. Susun laporan temuan
9. Minta persetujuan manusia
10. Eksekusi hanya yang disetujui

Daftar ini muncul di layar secara langsung, bukan diprogram kaku. Jika di langkah 5 ditemukan bahwa semua referensi valid, sistem langsung melompat ke langkah 8 tanpa menjalankan langkah 6 dan 7. Ini menunjukkan eksekusi adaptif.

### Kriteria 4: Human-in-the-Loop (Bab 05 butir 4)

Sistem wajib mempunyai gerbang persetujuan. Manusia menjadi penentu tujuan akhir dan validator keputusan kritis sebelum tindakan dieksekusi secara permanen oleh agen. Guidebook memberikan tiga contoh tindakan kritis, yaitu otorisasi transaksi, modifikasi data sensitif, dan pemicu aksi eksternal berisiko.

Telisik memiliki dua gerbang persetujuan:

| Gerbang | Apa yang Divalidasi | Kategori Guidebook |
|---|---|---|
| Gerbang 1, per rujukan | Pengguna menerima atau menolak setiap usulan perbaikan referensi satu per satu | Modifikasi data sensitif, yaitu mengubah isi dokumen akademik pengguna |
| Gerbang 2, pengiriman | Pengguna menekan tombol Setujui dan Kirim setelah melihat pratinjau berdampingan | Pemicu aksi eksternal berisiko, yaitu mengirim berkas ke pihak luar yang tidak dapat ditarik kembali |

Alasan kedua gerbang ini bukan formalitas:

- Gerbang 1 ada karena Crossref tidak mencakup semua literatur. Jika sistem langsung menghapus semua yang tidak ditemukan, ia justru merusak proposal pengguna dengan membuang referensi yang sah.
- Gerbang 2 ada karena mengirim berkas ke reviewer adalah tindakan yang tidak bisa ditarik kembali. Sekali terkirim, reputasi pengguna yang dipertaruhkan.

---

## Tech Stack

| Lapisan | Teknologi | Alasan Pemilihan |
|---|---|---|
| Backend | FastAPI (Python) | Ekosistem parsing PDF paling matang melalui PyMuPDF dan pdfplumber. Framework agen AI juga Python-first. Pengembangan paling cepat untuk tenggat 4 minggu |
| Frontend | Next.js (React) | Dokumentasi melimpah, mudah mencari bantuan, deploy instan ke Vercel. Cocok untuk 5 layar inti |
| Database | PostgreSQL via Supabase | Gratis, ada lapisan API otomatis, tidak perlu mengelola server sendiri |
| Orkestrasi Agen | LangGraph | Memiliki mekanisme jeda dan persetujuan bawaan yang sangat pas untuk kebutuhan Human-in-the-Loop |
| Model AI | Akan ditentukan | Slot ini sengaja dibiarkan terbuka untuk dipilih sendiri berdasarkan kebutuhan tim |
| Deployment Frontend | Vercel | Gratis, sekali push langsung tayang, sesuai bukti deployment yang diterima guidebook Bagian 11.3 |
| Deployment Backend | Railway | Gratis untuk skala kecil, mudah untuk FastAPI |

Catatan pemilihan: bottleneck proyek ini ada di API eksternal, yaitu batas laju Crossref dan panggilan model AI, bukan di kecepatan bahasa backend. Karena itu FastAPI dipilih demi kecepatan pengembangan, bukan Rust yang tidak akan terasa bedanya bagi pengguna tetapi akan memperlambat tim.

---

## System Prerequisites

Berikut kebutuhan sistem untuk menjalankan Telisik secara lokal:

| Kebutuhan | Versi Minimal |
|---|---|
| Python | 3.11 |
| Node.js | 20 LTS |
| PostgreSQL | 15 |
| Git | 2.40 |

Sistem operasi yang didukung: Linux, macOS, dan Windows. Proyek ini dikembangkan dan diuji utama pada Linux.

---

## Variabel Lingkungan

Salin `.env.example` menjadi `.env`, lalu isi nilainya. Berkas `.env` tidak boleh di-commit karena repositori ini publik.

| Variabel | Fungsi | Contoh Nilai |
|---|---|---|
| `DATABASE_URL` | String koneksi PostgreSQL (Supabase atau lokal) | `postgresql://user:password@host:5432/telisik` |
| `LLM_API_KEY` | Kunci API penyedia model AI | `isi_dengan_kunci_anda` |
| `LLM_MODEL` | Nama model AI yang dipakai | diisi setelah model ditentukan |
| `CROSSREF_MAILTO` | Surel kontak yang dikirim pada permintaan ke Crossref API | `tim@example.com` |
| `EMAIL_API_KEY` | Kunci layanan pengiriman surel | `isi_dengan_kunci_anda` |
| `EMAIL_FROM` | Alamat pengirim surel paket pengajuan | `noreply@example.com` |
| `NEXT_PUBLIC_API_URL` | URL backend yang dipanggil frontend | `http://localhost:8000` |

Catatan: daftar variabel di atas adalah templat awal dan disesuaikan dengan implementasi akhir.

---

## Getting Started

Catatan: nama folder dan perintah di bawah adalah templat dan disesuaikan dengan struktur repositori final.

1. Kloning repositori.

```
git clone <url-repositori>
cd telisik
```

2. Siapkan basis data PostgreSQL (lokal atau Supabase), lalu isi `DATABASE_URL` pada `.env`. Perintah migrasi skema ditambahkan setelah skema basis data final.

3. Jalankan backend.

```
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

4. Jalankan frontend pada terminal lain.

```
cd frontend
npm install
npm run dev
```

5. Buka `http://localhost:3000` dan masuk menggunakan akun pada bagian Demo Credential.

---

## Usage Example

Berikut contoh alur penggunaan Telisik dari sudut pandang pengguna.

1. Pengguna masuk menggunakan akun demo pada layar Beranda.
2. Pengguna klik Buat Proyek, beri nama proyek, misalnya "Hibah Pemula 2027".
3. Pengguna unggah dua berkas, yaitu panduan hibah dan draf proposal.
4. Pengguna tulis tujuan dengan bahasa biasa pada kolom yang tersedia, misalnya:

```
Periksa proposal saya terhadap panduan ini. Pastikan semua pustaka saya nyata dan masih valid. Saya mau kirim lusa.
```

5. Sistem menampilkan daftar langkah kerja di layar Ruang Kerja. Pengguna bisa melihat setiap sub-tugas berubah menjadi centang satu per satu.
6. Sistem menampilkan laporan temuan, misalnya kelebihan halaman, bagian terlewat, referensi tidak ditemukan, dan referensi yang sudah ditarik.
7. Pengguna meninjau setiap usulan perbaikan pada layar Gerbang Persetujuan, menerima atau menolak satu per satu.
8. Pengguna menekan tombol Setujui dan Kirim. Sistem menyimpan versi baru sebagai berkas terpisah dan mengirim paket.
9. Pengguna melihat jejak audit lengkap pada layar Riwayat.

---

## Demo Credential

Akun demo disediakan agar juri dapat menguji aplikasi tanpa hambatan otorisasi, sesuai guidebook Bagian 11.2.

| Atribut | Nilai |
|---|---|
| URL Aplikasi | akan diisi setelah deployment |
| Surel Demo | demo@telisik.example |
| Kata Sandi Demo | akan diisi sebelum pengumpulan |

Catatan: akun demo menggunakan data sintetis sepenuhnya. Tidak ada data pribadi nyata.

---

## Alur Kerja Sistem

Berikut alur kerja agen sesuai saran guidebook Bagian 22.2 yang harus dapat dibuktikan pada video demonstrasi.

```
Pengguna memberikan tujuan
        |
Agen memecah pekerjaan menjadi sub-tugas
        |
Agen memanggil tools, API, dan basis data
        |
Sistem mengolah hasil
        |
Agen mengajukan tindakan kritis untuk persetujuan
        |
Manusia menyetujui atau menolak
        |
Sistem hanya melanjutkan tindakan yang disetujui
```

Video demonstrasi berdurasi 90 detik sampai 3 menit dalam satu take berkelanjutan (Bab 09, hal. 16 sampai 17). Isinya ditampilkan berurutan: alur pengguna inti dari awal sampai selesai, eksekusi agen AI yang nyata (tool calling, pemanggilan API, atau kueri basis data), dan titik kendali manusia sebelum aksi kritis dieksekusi.

---

## Rencana Pengerjaan dan Pembagian Peran

Sesuai guidebook Bab 09, bagian Rencana Pengerjaan (hal. 14), yang mewajibkan pembagian peran teknis dan jadwal selama periode 7 Desember 2026 sampai 6 Januari 2027.

| Minggu | Tanggal | Fokus |
|---|---|---|
| 1 | 7 sampai 13 Desember 2026 | Rancangan arsitektur, skema basis data, keputusan model AI, data dummy, validasi Crossref, wawancara peneliti, mock-up lima layar |
| 2 | 14 sampai 20 Desember 2026 | Backend: pembaca dokumen, pembuat daftar periksa, pemeriksa aturan. Frontend mulai paralel (kerangka layar). Draf proposal bagian latar belakang dan solusi |
| 3 | 21 sampai 27 Desember 2026 | Integrasi agen AI: orkestrasi tool calling, alur reasoning, gerbang persetujuan. Integrasi frontend dan backend. Draf proposal bagian rancangan teknis |
| 4 | 28 Desember 2026 sampai 3 Januari 2027 | Pengujian end-to-end, deployment aktif dan pembekuan fitur (target 30 Desember), proposal final, poster, perekaman video |
| 5 | 4 sampai 6 Januari 2027 | Verifikasi tautan dan berkas, surat pernyataan orisinalitas, pengumpulan sebelum 6 Januari 2027 pukul 23.59 WIB (hindari unggah di menit terakhir) |

### Pembagian Peran

| Anggota | Peran | Tanggung jawab utama |
|---|---|---|
| Anggota 1 (APIP) | Lead Developer dan AI Engineer | Backend dan integrasi agen AI (tool calling, reasoning, human-in-the-loop, LangGraph), integrasi Crossref dan parsing PDF, database PostgreSQL, deploy backend ke Railway, README repositori, bagian teknis proposal, data dummy |
| Anggota 2 (TEGUH) | Frontend Developer dan UI/UX Designer | Lima layar Next.js, integrasi dengan backend, deploy frontend ke Vercel, poster karya, lead writer proposal teknis, riset dan wawancara peneliti pemula |
| Anggota 3 dan 4 (isi nama) | Video Producer dan QA | Video demonstrasi dan skenarionya, pitch deck Final, pengujian end-to-end, pemeriksaan deployment dan akun demo, surat pernyataan orisinalitas, verifikasi tautan dan berkas sebelum pengumpulan |

Seluruh anggota yang presentasi pada Final wajib mampu menjelaskan kode sumber, alur fitur, arsitektur, dan logika agen AI secara mendalam (Bab 10, hal. 22).

---

## Lisensi dan Acknowledgments

### Lisensi

Proyek ini dikembangkan untuk kompetisi Tech League 2026. Hak kekayaan intelektual atas karya tetap menjadi milik tim sesuai guidebook (Bab 07, Ketentuan Karya butir 5, hal. 10). Sebelum lisensi terbuka ditentukan setelah kompetisi selesai, seluruh hak atas kode dipegang tim. Daftar library beserta lisensinya dapat dilihat pada `requirements.txt` dan `package.json`.

### Acknowledgments

- Crossref REST API untuk layanan verifikasi metadata artikel ilmiah yang gratis dan terbuka. Dokumentasi tersedia pada https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- Retraction Watch Database untuk data penarikan artikel yang didistribusikan melalui Crossref. Dokumentasi tersedia pada https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/
- Google Developer Group on Campus IPB University sebagai penyelenggara Tech League 2026

### Deklarasi

Penggunaan alat bantu AI dalam pengembangan proyek ini akan dideklarasikan pada Surat Pernyataan Orisinalitas sesuai guidebook Bagian 13. Seluruh data demo bersifat sintetis atau data terbuka. Seluruh kutipan, data, dan pustaka pihak ketiga mencantumkan sumber dengan jelas.

---

Dokumen ini disusun pada 8 Desember 2026 sebagai dasar pengembangan proyek Telisik untuk Tech League 2026 Software Development Competition. Untuk keputusan final mengenai perubahan jadwal atau ketentuan teknis, selalu periksa Dashboard Peserta dan kanal resmi panitia.