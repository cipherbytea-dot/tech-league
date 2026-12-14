# Panduan Lengkap Tech League 2026 --- Software Development Competition

> **Sumber utama:** *Guidebook Software Development Competition --- Tech
> League 2026*, Google Developer Group on Campus IPB University, 27
> halaman.\
> **Cakupan:** Dokumen ini merangkum ketentuan, jadwal, persyaratan,
> mekanisme, penilaian, sanksi, FAQ, dan tautan penting yang tercantum
> dalam guidebook.\
> **Catatan:** Bedakan bagian **Ketentuan resmi** dari **Saran
> persiapan**. Saran bukan aturan panitia. Jika ada pembaruan, ikuti
> pengumuman resmi dan Dashboard Peserta.

## Daftar isi

1.  [Mengenal Tech League](#1-mengenal-tech-league)
2.  [Cabang Software Development](#2-cabang-software-development)
3.  [Tema dan kriteria teknis AI
    Agent](#3-tema-dan-kriteria-teknis-ai-agent)
4.  [Timeline resmi](#4-timeline-resmi)
5.  [Mekanisme Preliminary dan
    Final](#5-mekanisme-preliminary-dan-final)
6.  [Syarat peserta dan tim](#6-syarat-peserta-dan-tim)
7.  [Pendaftaran dan biaya](#7-pendaftaran-dan-biaya)
8.  [Ketentuan karya Preliminary](#8-ketentuan-karya-preliminary)
9.  [Proposal teknis](#9-proposal-teknis)
10. [Poster karya](#10-poster-karya)
11. [Repository dan deployment](#11-repository-dan-deployment)
12. [Video demonstrasi](#12-video-demonstrasi)
13. [Orisinalitas dan penggunaan AI](#13-orisinalitas-dan-penggunaan-ai)
14. [Ketentuan karya Final](#14-ketentuan-karya-final)
15. [Kriteria penilaian](#15-kriteria-penilaian)
16. [Pelanggaran dan sanksi](#16-pelanggaran-dan-sanksi)
17. [Gangguan dan kondisi khusus](#17-gangguan-dan-kondisi-khusus)
18. [Hadiah dan Juara Favorit](#18-hadiah-dan-juara-favorit)
19. [Awarding](#19-awarding)
20. [FAQ](#20-faq)
21. [Kontak dan tautan penting](#21-kontak-dan-tautan-penting)
22. [Saran persiapan tim](#22-saran-persiapan-tim)
23. [Checklist persiapan](#23-checklist-persiapan)
24. [Catatan akhir](#24-catatan-akhir)

------------------------------------------------------------------------

## 1. Mengenal Tech League

**Tech League 2026** adalah kompetisi tingkat nasional bagi pelajar
SMA/SMK sederajat dan mahasiswa yang diselenggarakan oleh **Google
Developer Group on Campus IPB University**. Guidebook menyebut 2026
sebagai edisi pertama Tech League.

Kompetisi memiliki tiga bidang: - Business Plan - Software Development -
UI/UX

Rangkaian kompetisi terdiri dari seleksi **Preliminary** secara online,
**Final** secara online untuk menentukan pemenang, dan **Awarding**
secara offline.

Tujuan umum kompetisi adalah menjadi wadah bagi peserta untuk
mengembangkan gagasan menjadi karya yang matang dan dapat
dipertanggungjawabkan, serta memperkuat kreativitas, pemahaman kebutuhan
pengguna, inovasi, dan kolaborasi manusia dengan AI.

## 2. Cabang Software Development

Cabang Software Development merupakan ruang implementasi nyata bagi
pelajar SMA/SMK dan mahasiswa untuk merancang solusi rekayasa modern
yang relevan dengan kebutuhan industri.

### Tujuan cabang

1.  Menguji kecakapan teknis peserta dalam membangun aplikasi berskala
    produksi yang mengintegrasikan agen AI.
2.  Mendorong solusi digital yang teruji dari aspek stabilitas,
    skalabilitas, dan keamanan data.
3.  Menghasilkan artefak perangkat lunak yang layak dipublikasikan
    sebagai portofolio profesional peserta.

### Bentuk tugas

Tim beranggotakan **2--4 orang** diminta untuk: 1. Menganalisis problem
statement. 2. Merancang arsitektur sistem dan batas interaksi
agen-manusia (*human-in-the-loop*). 3. Membangun produk perangkat lunak
utuh. 4. Menyusun proposal teknis, poster, dan video demonstrasi. 5.
Jika lolos, mempresentasikan serta mendemonstrasikan karya di hadapan
dewan juri.

## 3. Tema dan kriteria teknis AI Agent

### Tema

**"Agentic Era: Human-AI Collaboration in the Digital Economy"**

Tema mengajak peserta memandang AI bukan sebagai pengganti manusia,
melainkan mitra kerja. Kolaborasi manusia dan agen AI dapat meningkatkan
produktivitas, membuka model bisnis dan layanan baru, serta memperluas
akses ekonomi. Kolaborasi harus dirancang dengan pembagian peran yang
jelas, proses transparan, dan kendali tetap berada di tangan manusia.

### Empat kriteria teknis wajib

#### 3.1 Beyond Text Generation

Sistem bukan sekadar antarmuka tanya-jawab (*prompt-response wrapper*)
yang hanya mengembalikan teks tanpa memicu proses komputasi atau aksi
sistem lanjutan.

#### 3.2 Tool Calling / Action Execution

Agen AI harus dapat berinteraksi dengan lingkungan secara terprogram,
misalnya: - Memanggil API internal atau eksternal. - Melakukan kueri
basis data. - Membaca atau menulis berkas. - Memicu webhook layanan
pihak ketiga.

#### 3.3 Reasoning & Task Decomposition

Agen harus dapat menerima instruksi tingkat tinggi, memecahnya menjadi
tahapan kerja (*sub-tasks*), dan mengeksekusinya secara berurutan atau
adaptif.

#### 3.4 Human-in-the-Loop

Sistem wajib mempunyai gerbang persetujuan (*approval gate/checkpoint*).
Manusia menjadi penentu tujuan akhir dan validator keputusan kritis
sebelum tindakan dieksekusi secara permanen oleh agen.

Contoh tindakan kritis dalam guidebook: - Otorisasi transaksi. -
Modifikasi data sensitif. - Pemicu aksi eksternal berisiko.

**Inti tema:** produk harus menunjukkan agen yang melakukan pekerjaan
melalui tools, tetapi keputusan penting tetap dikendalikan manusia.

## 4. Timeline resmi

Seluruh waktu menggunakan **Waktu Indonesia Barat (WIB/UTC+7)**.

  Kegiatan                     Tanggal
  ---------------------------- ----------------------------------
  Early Bird Registration      7--9 Desember 2026
  Regular Registration         10 Desember 2026--4 Januari 2027
  Deadline pengumpulan karya   6 Januari 2027, 23.59 WIB
  Seleksi Preliminary          7--10 Januari 2027
  Pengumuman finalis           11 Januari 2027
  Voting Juara Favorit         11--19 Januari 2027
  Technical Meeting Finalis    12 Januari 2027
  Deadline Pitch Deck          16 Januari 2027, 23.59 WIB
  Presentasi Final             17 Januari 2027
  Pengumuman Juara             20 Januari 2027
  Awarding                     30 Januari 2027

### Aturan waktu dan pengumpulan

1.  Penanda waktu resmi adalah waktu server Dashboard Peserta.
2.  Email atau WhatsApp tidak menggantikan unggahan melalui dashboard.
3.  Keterlambatan satu menit berarti ditolak sistem.
4.  Tidak ada toleransi manual, kecuali terjadi gangguan teknis
    Dashboard Peserta yang diakui panitia.
5.  Perubahan jadwal diumumkan melalui kanal resmi dan berlaku sejak
    diumumkan.

## 5. Mekanisme Preliminary dan Final

### 5.1 Tahap Preliminary

1.  Preliminary merupakan seleksi pertama dan dilaksanakan sepenuhnya
    secara online.
2.  Seluruh tim mengembangkan produk, proposal teknis, poster, dan video
    demonstrasi secara mandiri selama periode 7 Desember 2026--6 Januari
    2027.
3.  Seluruh berkas diunggah melalui Dashboard Peserta paling lambat **6
    Januari 2027 pukul 23.59 WIB**.
4.  Dashboard Peserta adalah kanal resmi satu-satunya untuk pendaftaran
    dan pengumpulan karya. Berkas yang dikirim melalui kanal lain tidak
    diakui.
5.  Karya yang dikumpulkan pada batas waktu tersebut bersifat final dan
    dikunci. Peserta tidak diperkenankan mengubah arsitektur, kode
    program, maupun fitur inti aplikasi setelah deadline.
6.  **Lima tim terbaik** dipilih sebagai finalis. Pengumuman disampaikan
    melalui kanal resmi pada 11 Januari 2027.

### 5.2 Tahap Final

1.  Final merupakan tahap penentuan pemenang dan dilaksanakan secara
    online melalui Zoom pada **17 Januari 2027**.
2.  Finalis wajib mengonfirmasi kehadiran paling lambat **11 Januari
    2027 pukul 23.59 WIB**.
3.  Technical Meeting dilaksanakan secara daring pada **12 Januari
    2027** untuk membahas teknis pemaparan dan penentuan nomor urut
    presentasi.
4.  Periode 12--16 Januari difokuskan pada penyusunan pitch deck dan
    persiapan live demo.
5.  Pitch deck diunggah melalui Dashboard Peserta sebelum **16 Januari
    2027 pukul 23.59 WIB**.
6.  Presentasi terdiri dari **10 menit presentasi dan live demo**,
    dilanjutkan **10 menit tanya jawab** bersama dewan juri.
7.  Pengumuman hasil akhir dan pemenang dilaksanakan pada 20 Januari
    2027 melalui kanal resmi. Keputusan juri final dan tidak dapat
    diganggu gugat.

### 5.3 Voting Juara Favorit

-   Dilaksanakan online pada 11--19 Januari 2027, hingga pukul 23.59
    WIB.
-   Poster lima finalis diunggah melalui Instagram resmi GDG on Campus
    IPB University, **@gdgoc.ipb**.
-   Ketentuan pemungutan dan batas perhitungan suara diumumkan bersama
    publikasi poster.
-   Preview karya diakses melalui QR Code poster.
-   Tautan preview harus dapat diakses tanpa login dan aktif minimal
    hingga 19 Januari 2027.
-   Panitia tidak menjamin penilaian jika tautan preview tidak dapat
    diakses.

### 5.4 Awarding

Awarding berlangsung offline pada 30 Januari 2027. Rinciannya ada pada
bagian [Awarding](#19-awarding).

## 6. Syarat peserta dan tim

### Ketentuan peserta

1.  Peserta adalah siswa aktif SMA/SMK sederajat atau mahasiswa aktif
    D3, D4, atau S1 yang terdaftar pada sekolah/perguruan tinggi di
    Indonesia saat registrasi.
2.  Seluruh peserta dilombakan dalam satu kategori dengan bobot dan
    standar penilaian yang sama.
3.  Setiap peserta hanya boleh tergabung dalam **satu tim** dan hanya
    pada **satu cabang lomba**.
4.  Tim beranggotakan **2--4 orang**.
5.  Anggota boleh berasal dari sekolah, perguruan tinggi, program studi,
    jurusan, dan angkatan berbeda, termasuk tim campuran mahasiswa dan
    siswa SMA/SMK.
6.  Setiap tim memiliki satu ketua sebagai perwakilan komunikasi dengan
    panitia dan pengirim berkas. Informasi yang disampaikan kepada ketua
    dianggap telah diterima seluruh anggota.
7.  Nama tim harus sopan, tidak mengandung kata kasar, unsur SARA, atau
    nama merek/lembaga yang tidak berafiliasi.
8.  Susunan anggota dikunci saat registrasi ditutup. Tidak ada
    pergantian anggota. Tim tetap berjalan dengan anggota tersisa jika
    ada yang mengundurkan diri.
9.  Tim boleh didampingi mentor atau guru/dosen pembimbing. Mentor bukan
    anggota dan tidak dihitung dalam batas anggota tim.

### Ketentuan pelaksanaan

-   Peserta wajib mengikuti seluruh rangkaian kegiatan.
-   Peserta yang berhalangan hadir pada Final wajib mengonfirmasi kepada
    panitia paling lambat H-1 sebelum kegiatan.
-   Finalis yang mengundurkan diri digantikan tim cadangan sesuai urutan
    nilai tertinggi.
-   Panitia dapat memberikan sanksi atas pelanggaran.
-   Keputusan panitia dan dewan juri bersifat final dan tidak dapat
    diganggu gugat.
-   Informasi resmi disampaikan melalui kanal resmi.
-   Biaya pendaftaran yang telah dibayarkan **tidak dapat
    dikembalikan**, termasuk jika tim mengundurkan diri atau
    didiskualifikasi.

## 7. Pendaftaran dan biaya

### Alur pendaftaran

1.  Ketua tim mendaftar secara online melalui Dashboard Peserta.
2.  Satu tim cukup mendaftar satu kali pada satu bidang lomba.
3.  Ketua mengisi data tim dan seluruh anggota.
4.  Ketua mengunggah dokumen persyaratan, termasuk bukti mengikuti
    Instagram @gdgoc.ipb dan twibbon setiap anggota.
5.  Pembayaran dilakukan melalui payment gateway yang tersedia pada
    Dashboard Peserta.
6.  Tim yang telah diverifikasi ditandai dengan status **diterima** pada
    menu Status Tim dan dinyatakan sebagai peserta resmi.

### Dokumen persyaratan

Setiap anggota menyiapkan: 1. Bukti status pelajar/mahasiswa aktif
berupa Kartu Pelajar, Kartu Tanda Mahasiswa, atau surat keterangan
aktif. 2. Bukti mengikuti akun Instagram resmi GDG on Campus IPB
University, **@gdgoc.ipb**. 3. Bukti unggahan twibbon di akun Instagram
masing-masing peserta dengan menandai akun @gdgoc.ipb.

Tautan twibbon: <https://ipb.link/twibbon-tech-league>

### Biaya pendaftaran

  Periode      Tanggal                                     Biaya
  ------------ ---------------------------------- --------------
  Early Bird   7--9 Desember 2026                   Rp69.000/tim
  Regular      10 Desember 2026--4 Januari 2027     Rp79.000/tim

Pembayaran dilakukan melalui payment gateway di Dashboard Peserta.
Peserta memilih metode yang tersedia dan mengikuti instruksi hingga
transaksi berhasil.

## 8. Ketentuan karya Preliminary

### 8.1 Bentuk produk yang diterima

Produk harus berupa salah satu dari: - Aplikasi web (*browser-based*). -
Aplikasi ponsel Android atau iOS. - Aplikasi desktop Windows, macOS,
atau Linux.

Persyaratan produk: 1. Mengintegrasikan agen AI sesuai empat kriteria
pada tema. 2. Mengimplementasikan alur kerja otonom berbasis tool
calling serta batas kendali manusia yang jelas. 3. Berupa aplikasi
perangkat lunak interaktif utuh yang memiliki antarmuka pengguna dan
logika backend, bukan model AI mentah atau command-line prompt. 4. Bukan
gambar rancangan semata. Pada Final, produk harus menjadi aplikasi yang
dapat dijalankan (*working software*).

**Platform no-code:** Bubble atau FlutterFlow hanya diizinkan untuk
komponen antarmuka pendukung. Platform tersebut tidak boleh digunakan
untuk membangun keseluruhan arsitektur produk. Jika digunakan,
integrasinya wajib diuraikan pada bagian Rancangan Teknis proposal tanpa
mengurangi bobot penilaian kualitas teknis.

### 8.2 Berkas yang wajib dikumpulkan

  -----------------------------------------------------------------------
  Berkas                  Format                  Ketentuan utama
  ----------------------- ----------------------- -----------------------
  Proposal teknis         PDF                     Maksimal 10 halaman
                                                  isi, di luar sampul,
                                                  daftar pustaka, dan
                                                  lampiran

  Poster karya            JPG/PNG                 Vertikal 4:5, minimal
                                                  1080 × 1350 piksel

  Tautan repository kode  URL                     GitHub/GitLab public,
                                                  dengan README sesuai
                                                  ketentuan

  Tautan aplikasi         URL                     Deployment aktif yang
  berjalan                                        dapat diakses juri

  Video demonstrasi       URL                     Memenuhi ketentuan
                                                  video

  Surat pernyataan        PDF                     Template resmi,
  orisinalitas                                    ditandatangani secara
                                                  elektronik oleh ketua
                                                  tim pada berkas PDF,
                                                  disertai nama lengkap,
                                                  NIM/NISN, dan tanggal
                                                  tiap penandatangan

  Data identitas tim      Dashboard Peserta       Nama tim, ketua,
                                                  anggota, NIM/NISN,
                                                  program studi/jurusan,
                                                  dan perguruan
                                                  tinggi/sekolah tiap
                                                  anggota
  -----------------------------------------------------------------------

### 8.3 Ketentuan kelengkapan berkas

Karya **tidak dinilai** apabila: - Salah satu berkas wajib tidak
diunggah atau tidak diisi sampai batas waktu. - Berkas rusak, tautan
tidak dapat diakses (*permission denied*), atau tidak dapat dibuka
juri. - Repository berstatus privat, atau tautan meminta izin/login
tanpa akun demo yang tersedia saat pengecekan. - Surat pernyataan
orisinalitas tidak sesuai template atau tidak bertanda tangan.

Jika halaman melebihi batas: - Bagian isi yang melebihi batas tidak
dinilai. - Halaman daftar pustaka yang melebihi 1 halaman dan lampiran
yang melebihi 5 halaman tidak dinilai.

## 9. Proposal teknis

### 9.1 Susunan bagian proposal

Proposal disusun dengan urutan berikut. Bagian yang tidak ada dianggap
tidak lengkap.

#### A. Latar Belakang Masalah

Uraikan: - Masalah nyata yang diselesaikan pada sektor ekonomi
digital. - Pihak/target pengguna yang terdampak. - Bukti pendukung,
seperti data atau fakta lapangan. - Batasan ruang lingkup masalah.

#### B. Solusi yang Ditawarkan

Uraikan: - Bentuk produk: web, mobile, atau desktop. - 3--5 fitur
utama. - Keunggulan dibandingkan solusi eksisting. - Pembagian peran
agen AI dan kendali manusia (*human-in-the-loop*).

#### C. Rancangan Teknis

Wajib mencakup: 1. Diagram arsitektur sistem yang menampilkan hubungan
frontend, backend, database, dan komponen agen AI. 2. Alur kerja
pengguna dan interaksi agen (*user & agent workflow*). 3. Spesifikasi
integrasi AI: model/framework yang digunakan dan daftar alat eksternal
atau API yang dipanggil agen. 4. Tech stack beserta versi dan daftar
library/dependency utama.

#### D. Rencana Pengerjaan

Jelaskan pembagian peran teknis antaranggota serta jadwal/tahapan
pengembangan selama periode pengerjaan 7 Desember 2026--6 Januari 2027.

#### E. Dampak dan Keberlanjutan

Jelaskan tolok ukur keberhasilan, manfaat terukur bagi pengguna, potensi
implementasi nyata, serta rencana pengembangan sistem setelah kompetisi
selesai.

#### F. Kesimpulan dan Saran

Berisi ringkasan solusi dan batasan teknis sistem yang telah dibangun,
serta saran penyempurnaan teknis atas batasan tersebut dan pengembangan
lanjutan produk.

### 9.2 Tata tulis proposal

  -----------------------------------------------------------------------
  Butir                               Ketentuan
  ----------------------------------- -----------------------------------
  Bahasa                              Bahasa Indonesia

  Ukuran kertas                       A4

  Margin                              Kiri 4 cm, atas 3 cm, kanan 3 cm,
                                      bawah 3 cm

  Font                                Bebas, readable, dan konsisten

  Spasi                               1,5

  Batas halaman isi                   Maksimal 10 halaman

  Daftar pustaka                      Maksimal 1 halaman, di luar isi

  Lampiran                            Maksimal 5 halaman, di luar isi

  Blok kode                           Maksimal 10 baris per blok; font
                                      monospace Courier New 10 pt

  Ukuran berkas                       Maksimal 10 MB
  -----------------------------------------------------------------------

Daftar pustaka boleh menggunakan APA, IEEE, atau format lain secara
konsisten. Guidebook merekomendasikan IEEE untuk referensi teknis.

### 9.3 Ketentuan sampul proposal

Sampul harus menggunakan template sampul (*unified cover*) resmi Tech
League GDGoC IPB. Sampul memuat: 1. Judul karya dalam Bahasa Indonesia,
ringkas, dan mencerminkan solusi. 2. Label cabang: **"Tech League -
Software Development Competition"**. 3. Nama tim. 4. Nama lengkap
seluruh anggota beserta NIM/NISN masing-masing. 5. Nama sekolah atau
perguruan tinggi asal ketua tim. 6. Tahun pengumpulan. 7. Logo/identitas
perguruan tinggi boleh ditambahkan sebagai elemen visual, tetapi tidak
wajib.

Sampul tidak dihitung dalam batas 10 halaman isi dan tidak boleh memuat
penjelasan, abstrak, atau ringkasan isi proposal.

### 9.4 Ketentuan lampiran

Lampiran diletakkan setelah daftar pustaka, maksimal 5 halaman. Materi
pendukung yang boleh dimasukkan: 1. 3--6 screenshot utama dari antarmuka
aplikasi yang sudah berjalan, disertai keterangan ringkas satu baris
yang menjelaskan fungsi masing-masing halaman; gambar rancangan
antarmuka tambahan boleh disertakan jika diperlukan. 2. Potongan kode
atau pseudocode pendek, maksimal 10 baris per potongan, font monospace
10 pt. 3. Screenshot sistem, alat, atau lingkungan pengembangan yang
mendukung penjelasan rancangan teknis pada bagian isi. 4. Diagram/gambar
teknis tambahan yang tidak termuat pada bagian isi karena keterbatasan
halaman. 5. Diagram arsitektur, diagram alur kerja, tabel perbandingan,
ERD, skema basis data, dan sejenisnya.

Lampiran **tidak boleh** memuat penjelasan, narasi, atau analisis yang
seharusnya berada pada bagian isi proposal. Jika ditemukan, bagian
tersebut tidak dinilai.

### 9.5 Format penamaan berkas Preliminary

  -----------------------------------------------------------------------------------------
  Berkas                              Format penamaan
  ----------------------------------- -----------------------------------------------------
  Proposal teknis                     `SoftDev_[NamaTim]_[NamaKetuaTim]_Proposal.pdf`

  Poster karya                        `SoftDev_[NamaTim]_[NamaKetuaTim]_Poster.png` (atau
                                      `.jpg`)

  Surat pernyataan orisinalitas       `SoftDev_[NamaTim]_[NamaKetuaTim]_Orisinalitas.pdf`

  Tautan repository, aplikasi         Diisi pada kolom tautan di Dashboard Peserta
  berjalan, dan video                 
  -----------------------------------------------------------------------------------------

Contoh dari guidebook:
`SoftDev_LogicLabs_Cetta Ananta Maulana_Proposal.pdf`.

Penamaan yang salah ketik/tidak sesuai format tidak menggugurkan karya,
tetapi dikenai pengurangan 5 poin jika sampai batas waktu unggahan belum
diperbaiki.

## 10. Poster karya

Ketentuan poster: - Format JPG atau PNG. - Orientasi vertikal/potret
dengan rasio 4:5. - Resolusi minimal 1080 × 1350 piksel. - Memuat
identitas tim, judul, arsitektur/fitur utama, dan visual antarmuka. -
Memuat QR Code yang berisi tautan preview karya, seperti video demo,
repository, atau situs aplikasi. - Metode pembuatan bebas sesuai
kreativitas tim.

Poster digunakan untuk publikasi dan pemilihan Juara Favorit.

## 11. Repository dan deployment

### 11.1 Repository kode

Repository harus: - Menggunakan GitHub atau GitLab. - Berstatus
**public** agar juri dapat meninjau tanpa kendala otorisasi. - Memuat
`README.md` yang mencakup sembilan komponen berikut:

1.  Project header.
2.  Key feature.
3.  Tech stack.
4.  System prerequisites.
5.  Variabel lingkungan (*environment variables*).
6.  Getting started.
7.  Usage example.
8.  Demo credential.
9.  License & acknowledgments.

Pastikan tidak mengunggah secret, password, atau API key asli ke
repository.

### 11.2 Ketersediaan aplikasi

Tautan atau berkas rilis aplikasi wajib aktif dan dapat diakses tanpa
hambatan otorisasi hingga akhir masa Voting Juara Favorit, **19 Januari
2027**, termasuk setelah Final pada 17 Januari. Sertakan akun demo bila
diperlukan.

Setelah voting berakhir, tim diimbau tetap menjaga aplikasi tersedia
untuk kelancaran eksibisi atau demonstrasi seremonial pada Awarding 30
Januari 2027.

Jika terjadi kendala teknis atau kegagalan sistem pada pengujian mandiri
Preliminary maupun live demo Final, penilaian mengikuti rubrik yang
berlaku, termasuk kemungkinan pengurangan skor fungsionalitas dan
demonstrasi sistem.

### 11.3 Bukti deployment yang diterima

  -----------------------------------------------------------------------
  Jenis aplikasi                      Bukti deployment
  ----------------------------------- -----------------------------------
  Web                                 URL aktif, misalnya Vercel,
                                      Railway, Render, Cloud Run, atau
                                      sejenisnya; dapat diakses tanpa
                                      login atau menggunakan akun demo

  Android                             Tautan GitHub Release berisi APK
                                      dan instruksi instalasi pada README

  iOS                                 Tautan TestFlight atau GitHub
                                      Release berisi IPA dan instruksi
                                      instalasi

  Desktop                             Tautan GitHub Release berisi
                                      installer EXE, DMG, atau AppImage
                                      dan instruksi instalasi per sistem
                                      operasi
  -----------------------------------------------------------------------

Pada Preliminary, tautan aplikasi berjalan digunakan juri untuk
memverifikasi kesiapan dan melakukan pengujian fungsional aplikasi
secara mandiri (*smoke test*).

## 12. Video demonstrasi

### Ketentuan format

-   Durasi **90 detik sampai 3 menit**.
-   Resolusi minimal 720p.
-   Diunggah melalui YouTube (Unlisted) atau Google Drive (Anyone with
    the link can view).
-   Tautan dimasukkan pada kolom video di Dashboard Peserta.
-   Video wajib dapat diakses hingga 19 Januari 2027.
-   Rekaman layar harus satu *take* berkelanjutan. Potongan yang
    menyembunyikan error, kegagalan, atau percobaan ulang tidak
    diperbolehkan.
-   Narasi suara opsional; jika tidak ada suara, dapat digantikan teks
    di layar.
-   Rekaman harus menunjukkan versi aplikasi yang sama dengan tautan
    deployment dan repository pada batas waktu pengumpulan.
-   Jika terdapat perbedaan signifikan, panitia berhak meminta
    klarifikasi sesuai ketentuan orisinalitas.
-   Seluruh data yang ditampilkan wajib sintetis, dummy, atau open data
    sesuai lisensi.
-   Video dapat digunakan kembali sebagai video cadangan pada Final.

### Konten yang wajib ditampilkan secara berurutan

1.  Alur pengguna inti dari awal sampai selesai.
2.  Eksekusi agen AI secara nyata.
3.  Tool calling.
4.  Pemanggilan API atau kueri basis data yang terlihat.
5.  Titik kendali manusia sebelum aksi kritis dieksekusi.

Video demonstrasi menjadi acuan utama alur kerja *end-to-end* pada
Preliminary. Tautan aplikasi berjalan digunakan juri untuk verifikasi
kesiapan dan pengujian fungsional dasar (*smoke test*).

Jika video melebihi 3 menit, penilaian hanya sampai menit ke-3. Durasi
di luar rentang yang ditentukan dikenai pengurangan 5 poin sebagai
pelanggaran format.

## 13. Orisinalitas dan penggunaan AI

Ketentuan orisinalitas berlaku pada Preliminary dan tetap mengikat
hingga Final.

### 13.1 Yang boleh digunakan

1.  Ide, konsep, proyek, atau kode yang dibangun sebelum masa lomba dan
    belum pernah memenangkan kompetisi pada tingkat mana pun, termasuk
    versi pengembangan ulang, dengan syarat:
    -   Diadaptasi sesuai tema kompetisi.
    -   Fitur agen AI (tool calling, alur otonomi, dan
        human-in-the-loop) dibangun atau dikembangkan secara signifikan
        selama periode kompetisi, yaitu 7 Desember 2026--6 Januari 2027.
    -   Proposal Teknis menjelaskan bagian yang berasal dari proyek
        sebelumnya dan modul/fitur baru yang dikembangkan untuk Tech
        League.
2.  Library, framework, dan tool open-source sepanjang mematuhi
    lisensinya.
3.  Template atau boilerplate generik selama dikustomisasi secara
    signifikan dan didokumentasikan.
4.  Aset berlisensi, termasuk aset berbayar seperti gambar, ikon, dan
    font.
5.  Alat bantu AI seperti ChatGPT, GitHub Copilot, Claude, dan Gemini
    untuk brainstorming, dokumentasi, debugging, dan refactoring.
6.  Data publik atau data sintetis untuk pengujian dan demonstrasi.

### 13.2 Yang dilarang

1.  Menyalin kode dari sumber lain tanpa atribusi jelas atau lisensi
    yang mengizinkan pemakaian ulang.
2.  Membeli, menyewa, atau memesan proyek/kode jadi, misalnya dari
    Fiverr, Upwork, Fastwork, atau memakai template siap pakai tanpa
    kustomisasi dan integrasi agen AI yang nyata.
3.  Menyerahkan karya milik tim lain, termasuk menyalin, mengubah
    sedikit, atau mengadaptasi proposal dan kode tim lain.
4.  Mengikutsertakan karya, termasuk versi pengembangan ulang, yang
    pernah memenangkan kompetisi pada tingkat mana pun.
5.  Melibatkan profesional eksternal untuk mengerjakan logika inti,
    rancangan antarmuka utama, atau arsitektur sistem. Konsultasi
    singkat dan code review diperbolehkan. Pendampingan mentor
    diperbolehkan selama mentor tidak menulis kode inti.
6.  Menyisipkan malware atau kode berbahaya yang merusak, mencuri data,
    memanipulasi sistem, atau merugikan pengguna.

### 13.3 Deklarasi, hak cipta, dan data

-   Pemanfaatan AI diperbolehkan sebagai alat bantu dan wajib
    dideklarasikan pada Surat Pernyataan Orisinalitas.
-   Karya harus murni hasil kerja tim dan memenuhi ketentuan
    orisinalitas.
-   Karya yang pernah dibuat/diikutsertakan dalam kompetisi lain boleh
    diajukan jika belum pernah menang, disesuaikan dengan tema, dan
    dideklarasikan.
-   Hak kekayaan intelektual/hak cipta karya tetap menjadi milik tim
    peserta.
-   Panitia memiliki hak memublikasikan karya untuk dokumentasi dan
    promosi nonkomersial dengan tetap mencantumkan kredit tim dan
    anggotanya.
-   Karya dilarang memuat unsur SARA, pornografi, kekerasan, pencemaran
    nama baik, intimidasi, atau diskriminasi.
-   Seluruh kutipan, data, aset, dan pustaka pihak ketiga harus
    mencantumkan sumber dengan jelas.
-   Data pribadi orang lain harus menggunakan data sintetis/fiktif.
    Penggunaan data nyata hanya diperbolehkan jika tim memiliki bukti
    persetujuan tertulis dari pemilik data.

## 14. Ketentuan karya Final

### 14.1 Pembekuan karya

Karya yang dikumpulkan pada **6 Januari 2027 pukul 23.59 WIB** bersifat
final dan dikunci.

Finalis tidak diperkenankan mengubah: - Arsitektur. - Kode program. -
Fitur inti aplikasi.

Finalis hanya menambahkan pitch deck dan menjaga aplikasi tetap aktif.

Perawatan sistem yang diperbolehkan dan tidak dihitung sebagai perubahan
karya: - Restart server. - Redeploy pada commit yang sama. -
Memperpanjang hosting. - Mengisi ulang kuota atau API key. - Reset akun
demo dengan data dummy. - Merekam ulang video cadangan atas versi karya
yang sudah dibekukan.

### 14.2 Ketersediaan aplikasi dan preview

1.  Deployment harus tetap aktif dan dapat diakses tanpa hambatan
    otorisasi hingga 19 Januari 2027, termasuk setelah Final 17 Januari.
2.  Sertakan akun demo bila diperlukan.
3.  Tautan preview pada QR Code poster harus dapat diakses tanpa login
    dan aktif minimal sampai 19 Januari 2027.
4.  Setelah voting, tim diimbau tetap menjaga aplikasi tersedia untuk
    eksibisi/demonstrasi seremonial pada Awarding 30 Januari.

### 14.3 Berkas wajib Final

  -----------------------------------------------------------------------
  Berkas                  Format                  Ketentuan
  ----------------------- ----------------------- -----------------------
  Pitch Deck Presentasi   PDF/PPTX sesuai         Diunggah melalui
                          ketentuan Dashboard     Dashboard Peserta
                          Peserta                 sebelum 16 Januari 2027
                                                  pukul 23.59 WIB

  -----------------------------------------------------------------------

Pitch deck wajib memuat: - Struktur materi presentasi. - Daftar
library/dependency utama beserta masing-masing lisensinya. - Deklarasi
penggunaan alat AI.

Materi pitch deck dirancang untuk pemaparan maksimal 10 menit, mencakup
presentasi konsep/arsitektur dan demonstrasi langsung aplikasi.

Pitch deck dan seluruh demonstrasi wajib menggunakan data sintetis/dummy
atau dataset publik terbuka yang sesuai lisensi. Dilarang menampilkan
data pribadi atau transaksi nyata milik orang lain tanpa bukti
persetujuan tertulis.

### 14.4 Mentor pada Final

1.  Tim boleh membawa mentor ke sesi penjurian.
2.  Mentor bukan anggota tim dan tidak dihitung dalam batas 2--4 orang.
3.  Mentor dapat berupa guru, dosen, atau pihak eksternal yang
    disepakati tim; identitasnya dilaporkan saat konfirmasi kehadiran.
4.  Mentor tidak boleh mempresentasikan karya, menjawab, atau
    membisikkan jawaban pada sesi Final.
5.  Maksimal satu mentor boleh membantu operasional presentasi, seperti
    menjalankan slide atau screen share.
6.  Mentor wajib keluar dari breakout room saat sesi tanya jawab
    dimulai.

### 14.5 Live demo dan tanya jawab

1.  Produk wajib berjalan sebagai aplikasi fungsional nyata (*working
    software*), bukan gambar rancangan atau sekadar pemutaran ulang
    video.
2.  Final dilaksanakan daring melalui Zoom pada 17 Januari 2027.
3.  Alokasi waktu: 10 menit presentasi dan live demo melalui screen
    share, lalu 10 menit tanya jawab bersama dewan juri.
4.  Finalis wajib menyiapkan demonstrasi cadangan sebelum hari-H, berupa
    video Preliminary atau rekaman baru atas versi karya yang sudah
    dibekukan.
5.  Jika terjadi kendala teknis/kegagalan sistem, waktu pemulihan
    maksimal **2 menit**, termasuk perpindahan ke perangkat cadangan.
6.  Timer presentasi 10 menit tetap berjalan selama
    pemulihan/perpindahan.
7.  Jika setelah 2 menit sistem belum dapat didemonstrasikan, tim harus
    beralih ke video cadangan.
8.  Jika video cadangan tidak tersedia, penilaian mengikuti rubrik atas
    aspek yang telah disampaikan.
9.  Seluruh anggota yang mempresentasikan wajib mampu menjelaskan source
    code, alur fitur, arsitektur sistem, dan logika kerja agen AI secara
    mendalam pada sesi tanya jawab.
10. Jika muncul dugaan karya bukan buatan tim atau ada ketidaksesuaian
    deklarasi, panitia berhak meminta klarifikasi dan bukti lebih
    lanjut.

## 15. Kriteria penilaian

### 15.1 Penilaian Preliminary

  ------------------------------------------------------------------------
  Kriteria                                     Bobot Indikator
  --------------------- ---------------------------- ---------------------
  Implementasi Agen AI                           25% Kemampuan tool
  & Kolaborasi Manusia                               calling/action
                                                     execution, otonomi
                                                     eksekusi tugas, batas
                                                     kendali manusia yang
                                                     jelas dan teruji
                                                     melalui video serta
                                                     pengujian mandiri
                                                     pada deployment

  Fungsionalitas &                               20% Kestabilan aplikasi
  Kualitas Teknis                                    web/mobile/desktop,
  Produk                                             pembuktian alur kerja
                                                     end-to-end pada
                                                     video, kualitas
                                                     repository (README,
                                                     struktur,
                                                     dokumentasi), dan
                                                     kelengkapan fitur
                                                     utama

  Identifikasi Masalah                           20% Ketajaman analisis
  & Nilai Solusi                                     masalah di sektor
                                                     ekonomi digital,
                                                     ketepatan target satu
                                                     pelanggan utama,
                                                     orisinalitas, dan
                                                     keunggulan solusi
                                                     dibanding sistem
                                                     eksisting

  Arsitektur Sistem &                            15% Kejelasan dan
  Rekayasa Teknis                                    kelogisan arsitektur
                                                     dalam proposal,
                                                     ketepatan pemilihan
                                                     tech stack, integrasi
                                                     API atau model AI
                                                     yang efisien

  Rancangan UI/UX &                              10% Kemudahan penggunaan,
  Visual Poster                                      konsistensi desain
                                                     antarmuka, kejelasan
                                                     informasi, estetika
                                                     poster, dan QR Code
                                                     menuju preview karya

  Potensi Dampak &                               10% Manfaat terukur bagi
  Keberlanjutan                                      pengguna sasaran dan
                                                     kejelasan roadmap
                                                     pengembangan produk
                                                     pascakompetisi

  **Total**                                 **100%** Evaluasi berbasis
                                                     proposal teknis,
                                                     poster, repository,
                                                     live deployment, dan
                                                     video
  ------------------------------------------------------------------------

### 15.2 Penilaian Final

  --------------------------------------------------------------------------
  Kriteria                                     Bobot Indikator
  --------------------- ---------------------------- -----------------------
  Demonstrasi Live &                             30% Keberhasilan live demo
  Eksekusi Agen AI                                   tanpa kendala,
                                                     keandalan eksekusi
                                                     tugas otonom AI, dan
                                                     responsivitas kendali
                                                     manusia
                                                     (*human-in-the-loop*)

  Penguasaan Teknis &                            25% Kedalaman pemahaman
  Tanya Jawab                                        arsitektur dan
                                                     algoritma, kepemilikan
                                                     kode sumber (*code
                                                     ownership*), serta
                                                     ketepatan menjawab
                                                     pertanyaan teknis juri

  Fungsionalitas &                               20% Performa saat diuji
  Stabilitas Aplikasi                                langsung, ketahanan
                                                     penanganan kesalahan
                                                     (*error handling*), dan
                                                     kelancaran alur kerja
                                                     ujung ke ujung

  Kualitas Presentasi &                          15% Kejelasan struktur
  Pitch Deck                                         materi, efektivitas
                                                     visual pitch deck,
                                                     kelengkapan deklarasi
                                                     AI/library, dan
                                                     ketepatan manajemen
                                                     waktu 10 menit

  UI/UX & Kesiapan                               10% Kemudahan navigasi
  Pengguna                                           antarmuka saat
                                                     didemonstrasikan dan
                                                     kesiapan solusi untuk
                                                     diaplikasikan secara
                                                     nyata

  **Total**                                 **100%** Evaluasi berbasis pitch
                                                     deck, live demo
                                                     aplikasi, dan sesi
                                                     tanya jawab
  --------------------------------------------------------------------------

## 16. Pelanggaran dan sanksi

### Tingkatan pelanggaran

  -----------------------------------------------------------------------
  Jenis                   Contoh                  Sanksi/konsekuensi
  ----------------------- ----------------------- -----------------------
  Ringan                  Berkas tidak sesuai     Pengurangan nilai 5
                          format                  poin

  Sedang                  Ketidakhadiran tanpa    Pengurangan nilai 15
                          izin pada kegiatan,     poin
                          tidak menaati arahan    
                          panitia, atau           
                          pelanggaran tata tertib 

  Besar                   Plagiarisme, pemalsuan  Diskualifikasi dan
                          data/dokumen,           pencabutan penghargaan
                          penggunaan AI atau      
                          karya pihak lain tanpa  
                          deklarasi, kecurangan,  
                          joki, memuat konten     
                          terlarang, atau         
                          mengganggu jalannya     
                          kegiatan                
  -----------------------------------------------------------------------

### Ketentuan pelanggaran lainnya

1.  Panitia berhak menentukan tingkat pelanggaran dan konsekuensinya
    berdasarkan bukti dan bobot pelanggaran.
2.  Pelanggaran oleh satu anggota berlaku bagi seluruh tim.
3.  Tim yang didiskualifikasi tidak mendapat pengembalian biaya
    pendaftaran.
4.  Dugaan pelanggaran dapat berasal dari temuan panitia, laporan juri,
    atau laporan peserta lain dan diperiksa berdasarkan bukti.
5.  Tim yang diduga melanggar diberi kesempatan klarifikasi melalui
    ketua tim dalam waktu maksimal **1 × 24 jam**.
6.  Keputusan pelanggaran ditetapkan panitia dan disampaikan kepada
    ketua tim.
7.  Jika pelanggaran ditemukan setelah pengumuman hasil atau penyerahan
    penghargaan, panitia berhak mengubah hasil dan mencabut penghargaan.

## 17. Gangguan dan kondisi khusus

### 17.1 Persiapan peserta

Peserta bertanggung jawab menyiapkan perangkat dan koneksi internet
sebelum setiap kegiatan. Gangguan akibat kurangnya persiapan tidak
mendapat toleransi.

### 17.2 Pelaporan kendala

Peserta yang mengalami kendala saat mengunggah karya atau mengikuti
kegiatan harus: 1. Segera melapor melalui menu Bantuan di Dashboard
Peserta. 2. Menghubungi narahubung Software Development, **Cetta Ananta
Maulana (+62 812-2193-9403)**. 3. Menyertakan bukti, misalnya tangkapan
layar. 4. Melapor sebelum kegiatan selesai; laporan setelah kegiatan
selesai tidak diproses.

### 17.3 Jika Dashboard Peserta bermasalah

Panitia dapat mengumumkan informasi lanjutan melalui kanal resmi,
membuka kembali akses unggah, memberi perpanjangan waktu, atau
menjadwalkan ulang.

### 17.4 Keadaan mendesak

Peserta yang sakit atau mengalami musibah dapat mengajukan permohonan
kepada panitia disertai bukti yang jelas. Panitia menilai setiap
permohonan dan berhak menolaknya.

### 17.5 Keadaan kahar (*force majeure*)

Keadaan kahar adalah kejadian di luar kendali panitia dan peserta,
misalnya bencana alam, gangguan listrik/jaringan skala luas, atau
kebijakan pemerintah.

Dalam keadaan tersebut: - Panitia berhak mengubah jadwal, format, atau
mekanisme kegiatan. - Peserta tidak dapat menuntut ganti rugi. -
Perubahan diumumkan melalui kanal resmi dan berlaku sejak diumumkan. -
Hal yang belum diatur diputuskan panitia; keputusan panitia bersifat
final.

## 18. Hadiah dan Juara Favorit

### 18.1 Prize Pool

Penghargaan pada setiap kategori bidang lomba:

  Peringkat       Penghargaan
  --------------- -------------------------------------
  Juara 1         Uang pembinaan + Sertifikat + Piala
  Juara 2         Uang pembinaan + Sertifikat + Piala
  Juara 3         Uang pembinaan + Sertifikat + Piala
  Juara Favorit   Uang pembinaan + Sertifikat

**Guidebook tidak mencantumkan nominal uang pembinaan.**

### 18.2 Juara Favorit

-   Voting berlangsung online 11--19 Januari 2027 hingga pukul 23.59
    WIB.
-   Poster lima finalis dipublikasikan melalui Instagram @gdgoc.ipb.
-   Ketentuan pemungutan dan batas perhitungan suara diumumkan bersamaan
    dengan publikasi.
-   Preview karya diakses melalui QR Code poster.
-   Preview wajib dapat diakses tanpa login dan aktif minimal hingga 19
    Januari 2027.
-   Panitia tidak menjamin penilaian jika tautan preview tidak dapat
    diakses.

## 19. Awarding

1.  Awarding diselenggarakan **secara offline** pada 30 Januari 2027.
2.  Kegiatan terbuka untuk umum dan menjadi kesempatan networking
    antarsekolah/perguruan tinggi.
3.  Tim pemenang wajib mengirimkan minimal satu orang perwakilan untuk
    hadir dan menerima penghargaan secara langsung.
4.  Tim pemenang yang tidak mengirimkan perwakilan dianggap melepaskan
    haknya dan hadiah dapat ditangguhkan.
5.  Awarding bersifat seremonial dan tidak mengubah hasil penilaian
    Final.
6.  Biaya transportasi dan akomodasi ditanggung peserta.

## 20. FAQ

  -----------------------------------------------------------------------
  Pertanyaan                          Jawaban dalam guidebook
  ----------------------------------- -----------------------------------
  Apakah boleh mendaftar sendiri?     Tidak. Tim terdiri dari 2--4 orang.

  Apakah anggota boleh beda kampus?   Boleh. Anggota dapat berasal dari
                                      jurusan, angkatan, dan perguruan
                                      tinggi berbeda.

  Apakah ada case dari panitia?       Tidak. Peserta memilih masalah
                                      sendiri sesuai tema dan wajib
                                      menetapkan satu masalah utama serta
                                      satu pelanggan utama.

  Apakah boleh memakai AI?            Boleh dengan deklarasi penggunaan.
                                      Isi karya tetap menjadi tanggung
                                      jawab tim.

  Apakah boleh mendaftar lebih dari   Tidak. Setiap peserta hanya boleh
  satu cabang lomba?                  terdaftar pada satu cabang lomba.

  Apakah boleh merevisi karya setelah Tidak. Karya terkunci sejak batas
  Preliminary?                        waktu Preliminary. Finalis tidak
                                      mengubah kode, arsitektur, atau
                                      fitur aplikasi; hanya menyiapkan
                                      pitch deck dan menjaga aplikasi
                                      tetap aktif.

  Bagaimana jika terlambat            Dashboard menutup unggahan otomatis
  mengumpulkan karya?                 pada deadline. Karya yang belum
                                      terunggah tidak diterima, kecuali
                                      ada gangguan platform yang
                                      dikonfirmasi panitia.

  Apakah panitia menanggung biaya ke  Tidak. Perjalanan, penginapan, dan
  Awarding?                           konsumsi tidak ditanggung panitia.

  Bagaimana jika pembayaran atau data Laporkan melalui menu Bantuan
  bermasalah?                         Dashboard Peserta atau hubungi
                                      Cetta Ananta Maulana (+62
                                      812-2193-9403).
  -----------------------------------------------------------------------

## 21. Kontak dan tautan penting

### Narahubung

  Bidang                 Narahubung
  ---------------------- --------------------------------------------
  Business Plan          Radithya Dhiyurrahman --- +62 811-8990-927
  Software Development   Cetta Ananta Maulana --- +62 812-2193-9403
  UI/UX                  Rifqi Adli Hernawan --- +62 822-2623-4351

Untuk pertanyaan seputar pendaftaran, pembayaran, dan verifikasi,
guidebook mencantumkan narahubung sesuai bidang lomba.

### Tautan/kanal yang tercantum

-   Twibbon: <https://ipb.link/twibbon-tech-league>
-   Instagram GDG on Campus IPB: <https://www.instagram.com/gdgoc.ipb/>
-   Website informasi resmi: <https://gdgocipb.com>
-   Dashboard Peserta: tautan bertuliskan "Akses di sini" pada bagian
    Tautan Penting guidebook.
-   Template Surat Pernyataan Orisinalitas: tautan bertuliskan "Unduh di
    sini" pada bagian Tautan Penting guidebook.
-   Twibbon: tautan "Akses di sini" pada bagian Tautan Penting
    guidebook.
-   Template Cover Proposal: guidebook menampilkan placeholder
    `[link cover proposal]`, bukan URL yang terbaca.

**Catatan tautan:** Salinan guidebook yang diperiksa menampilkan
beberapa hyperlink sebagai teks "Akses di sini"/"Unduh di sini" tanpa
URL tujuan yang dapat dibaca pada hasil ekstraksi. Karena itu, URL
Dashboard, template surat, dan template cover tidak ditebak di dokumen
ini. Gunakan tautan langsung dari PDF asli atau kanal resmi panitia.

## 22. Saran persiapan tim

> Bagian ini adalah rekomendasi persiapan, bukan ketentuan resmi
> tambahan dari panitia.

### 22.1 Pilih masalah secara terarah

Karena panitia tidak menyediakan case, tim memilih masalah sendiri.
Tetapkan satu masalah utama dan satu pelanggan utama. Cari bukti bahwa
masalah tersebut benar-benar terjadi, lalu batasi ruang lingkup agar
dapat diselesaikan dalam waktu pengerjaan.

### 22.2 Rancang alur agen yang bisa dibuktikan

Pastikan demo menunjukkan: 1. Pengguna memberikan tujuan. 2. Agen
memecah pekerjaan menjadi sub-tugas. 3. Agen memanggil
tools/API/database. 4. Sistem mengolah hasil. 5. Agen mengajukan
tindakan kritis untuk persetujuan. 6. Manusia menyetujui atau menolak.
7. Sistem hanya melanjutkan tindakan yang disetujui.

### 22.3 Prioritaskan kualitas implementasi

Jangan hanya mengejar banyak fitur. Pastikan fitur utama benar-benar
berfungsi, stabil, dan dapat didemonstrasikan dari awal sampai akhir.

### 22.4 Jaga repository dan deployment

-   Lengkapi README sesuai sembilan komponen wajib.
-   Gunakan repository public.
-   Sediakan akun demo bila diperlukan.
-   Dokumentasikan environment variable tanpa membocorkan secret.
-   Uji tautan dari perangkat/jaringan lain.
-   Pertahankan aplikasi tetap aktif sampai periode yang diwajibkan.

### 22.5 Latihan Final sejak dini

Rubrik Final memberi bobot besar pada live demo dan penguasaan teknis.
Semua anggota yang tampil sebaiknya memahami kode, alur fitur,
arsitektur, integrasi AI, dan batas kendali manusia.

## 23. Checklist persiapan

Gunakan daftar ini untuk memeriksa kesiapan tim.

### A. Tim dan pendaftaran

-   [ ] Tim terdiri dari 2--4 orang.
-   [ ] Ketua tim ditentukan.
-   [ ] Nama tim sesuai ketentuan.
-   [ ] Seluruh anggota memenuhi syarat peserta.
-   [ ] Setiap anggota mengikuti @gdgoc.ipb.
-   [ ] Setiap anggota mengunggah twibbon dan menandai @gdgoc.ipb.
-   [ ] Bukti status aktif setiap anggota disiapkan.
-   [ ] Pembayaran dilakukan dan status tim terverifikasi.

### B. Pengembangan aplikasi

-   [ ] Masalah utama dan satu target pelanggan ditentukan.
-   [ ] Produk berbentuk aplikasi web, mobile, atau desktop.
-   [ ] Produk memiliki frontend dan backend.
-   [ ] Sistem bukan sekadar chatbot respons teks.
-   [ ] Tool calling/action execution berfungsi.
-   [ ] Reasoning dan task decomposition diterapkan.
-   [ ] Human-in-the-loop berfungsi untuk tindakan kritis.
-   [ ] Alur kerja end-to-end diuji.
-   [ ] Data demo sintetis/dummy atau open data sesuai lisensi.
-   [ ] Aplikasi di-deploy dan dapat diakses.

### C. Berkas Preliminary

-   [ ] Proposal teknis PDF selesai.
-   [ ] Isi proposal maksimal 10 halaman.
-   [ ] Sampul memakai template resmi.
-   [ ] Urutan bagian proposal sesuai ketentuan.
-   [ ] Daftar pustaka maksimal 1 halaman.
-   [ ] Lampiran maksimal 5 halaman.
-   [ ] Ukuran PDF maksimal 10 MB.
-   [ ] Poster JPG/PNG, vertikal 4:5, minimal 1080 × 1350 piksel.
-   [ ] Poster memuat identitas tim, judul, arsitektur/fitur utama,
    visual antarmuka, dan QR Code.
-   [ ] QR Code mengarah ke preview yang dapat diakses.
-   [ ] Repository GitHub/GitLab berstatus public.
-   [ ] README memuat sembilan komponen wajib.
-   [ ] Tautan aplikasi berjalan dapat diakses juri.
-   [ ] Video berdurasi 90 detik--3 menit dan minimal 720p.
-   [ ] Video satu take berkelanjutan dan memperlihatkan alur wajib.
-   [ ] Video dapat diakses hingga 19 Januari 2027.
-   [ ] Surat orisinalitas memakai template resmi dan ditandatangani
    sesuai ketentuan.
-   [ ] Penggunaan AI, karya sebelumnya, aset, data, dan library pihak
    ketiga dideklarasikan/diberi atribusi sesuai aturan.
-   [ ] Nama berkas mengikuti format.
-   [ ] Semua berkas dan tautan diperiksa ulang.
-   [ ] Semua berkas diunggah melalui Dashboard Peserta sebelum
    deadline.

### D. Jika lolos Final

-   [ ] Konfirmasi kehadiran sebelum 11 Januari 2027 pukul 23.59 WIB.
-   [ ] Mengikuti Technical Meeting 12 Januari.
-   [ ] Pitch deck selesai.
-   [ ] Pitch deck mencantumkan struktur materi.
-   [ ] Daftar library/dependency dan lisensinya dicantumkan.
-   [ ] Deklarasi penggunaan AI dicantumkan.
-   [ ] Pitch deck diunggah sebelum 16 Januari 2027 pukul 23.59 WIB.
-   [ ] Aplikasi tetap pada versi yang dibekukan.
-   [ ] Live demo diuji.
-   [ ] Video cadangan tersedia.
-   [ ] Presentasi dilatih maksimal 10 menit.
-   [ ] Sesi tanya jawab dipersiapkan.
-   [ ] Anggota yang presentasi memahami source code dan arsitektur.

### E. Setelah Final

-   [ ] Aplikasi dan preview tetap aktif hingga 19 Januari 2027.
-   [ ] Memantau pengumuman pemenang 20 Januari 2027.
-   [ ] Jika menang, menyiapkan minimal satu perwakilan untuk Awarding
    30 Januari 2027.
-   [ ] Memperhitungkan biaya transportasi dan akomodasi sendiri.

## 24. Catatan akhir

Hal-hal paling penting yang perlu diingat:

1.  **Bukan chatbot biasa:** AI Agent harus mampu menggunakan tools dan
    menjalankan aksi.
2.  **Human-in-the-loop wajib:** keputusan kritis harus memiliki gerbang
    persetujuan manusia.
3.  **Produk harus nyata:** aplikasi memiliki antarmuka dan backend;
    pada Final harus dapat dijalankan.
4.  **Berkas lengkap:** satu berkas wajib yang hilang/tidak dapat
    diakses dapat menyebabkan karya tidak dinilai.
5.  **Karya dibekukan:** setelah deadline Preliminary, kode, arsitektur,
    dan fitur inti tidak boleh diubah.
6.  **Deklarasi dan atribusi:** penggunaan AI, karya terdahulu, aset,
    data, dan pustaka pihak ketiga harus ditangani sesuai aturan.
7.  **Demo dan penguasaan teknis:** tim harus mampu menunjukkan aplikasi
    berjalan dan menjelaskan kode serta arsitekturnya.

Dokumen ini disusun berdasarkan guidebook 27 halaman. Untuk keputusan
final mengenai perubahan jadwal, tautan, format unggahan, dan instruksi
teknis terbaru, selalu periksa Dashboard Peserta dan kanal resmi
panitia.
