# Telisik

Asisten Kepatuhan dan Keaslian Proposal berbasis AI Agent.

Telisik membantu peneliti pemula dan dosen muda memeriksa proposal mereka terhadap panduan resmi. Sistem membaca panduan, membangun daftar periksa, mengukur format langsung dari berkas, memindai konsistensi isi, memverifikasi setiap daftar pustaka ke beberapa sumber terbuka, mengecek apakah ada referensi yang sudah ditarik oleh penerbit, lalu memperbaiki berkas dan menampilkan perbedaannya. Sistem berhenti dan meminta persetujuan manusia sebelum menyimpan versi final atau mengirimkannya.

Telisik bukan chatbot. Ia bekerja melalui alat, bertindak berdasarkan data, dan tidak pernah mengambil keputusan kritis tanpa izin manusia.

---

## Status Dokumen

| Atribut | Nilai |
|---|---|
| Versi dokumen | 0.4 |
| Tanggal revisi | 17 Desember 2026 |
| Sifat dokumen | Rancangan dasar (blueprint), bukan laporan produk jadi |
| Tahap proyek | Minggu 2 periode pengerjaan |

Dokumen ini adalah pondasi dasar pengembangan. Seluruh uraian fitur, alur, dan antarmuka menjelaskan rancangan yang akan dibangun, bukan fungsi yang sudah berjalan.

Bagian yang belum lengkap dan akan dilengkapi pada revisi berikutnya:

- Diagram arsitektur sistem
- Skema basis data
- Kontrak API antara frontend dan backend
- Spesifikasi rinci parameter setiap alat agen
- Nama Anggota 3 dan Anggota 4
- Tautan deployment dan kata sandi akun demo
- Konfirmasi lisensi pustaka dan ketentuan layanan pihak ketiga

---

## Daftar Isi

1. Tentang Proyek
2. Mengapa Ide Ini Dipilih
3. Masalah yang Diselesaikan
4. Key Feature
5. Pemenuhan Kriteria Teknis AI Agent
6. Batasan Klaim, Privasi, dan Keamanan
7. Tech Stack
8. System Prerequisites
9. Variabel Lingkungan
10. Getting Started
11. Usage Example
12. Demo Credential
13. Alur Kerja Sistem
14. Tolok Ukur Keberhasilan
15. Batasan Teknis dan Saran Penyempurnaan
16. Roadmap Pascakompetisi
17. Rencana Pengerjaan dan Pembagian Peran
18. Lisensi dan Acknowledgments
19. Glosarium
20. Dasar Hukum Proposal Fiktif (Referensi)

### Pemetaan Komponen Wajib README

Guidebook Bagian 11.1 mewajibkan sembilan komponen dalam README.

| Komponen Wajib | Letak pada Dokumen |
|---|---|
| Project header | Judul dan paragraf pembuka |
| Key feature | Bagian Key Feature |
| Tech stack | Bagian Tech Stack |
| System prerequisites | Bagian System Prerequisites |
| Variabel lingkungan | Bagian Variabel Lingkungan |
| Getting started | Bagian Getting Started |
| Usage example | Bagian Usage Example |
| Demo credential | Bagian Demo Credential |
| License and acknowledgments | Bagian Lisensi dan Acknowledgments |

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
| Pelanggan Utama | Peneliti pemula dan dosen muda yang menyiapkan proposal penelitian, pengabdian masyarakat, atau pendidikan |

---

## Mengapa Ide Ini Dipilih

Setiap keputusan desain Telisik ditelusuri kembali ke bagian terkait dalam Guidebook Tech League 2026.

### Kesesuaian dengan Tema

Tema kompetisi adalah "Agentic Era: Human-AI Collaboration in the Digital Economy" pada guidebook Bagian 3. Tema ini menuntut AI sebagai mitra kerja, bukan pengganti manusia, dengan pembagian peran jelas, proses transparan, dan kendali tetap di tangan manusia.

| Aspek Tema | Implementasi Telisik |
|---|---|
| AI sebagai mitra kerja | Sistem melakukan pengukuran dan pemeriksaan repetitif yang melelahkan bagi manusia |
| Pembagian peran jelas | Sistem mengukur, memeriksa, dan menyiapkan perbaikan. Pengusul memvalidasi, peninjau mengotorisasi |
| Proses transparan | Setiap langkah agen terlihat di layar, setiap temuan menunjuk halaman bukti |
| Kendali di tangan manusia | Tidak ada berkas yang disimpan permanen atau dikirim tanpa persetujuan eksplisit |

Tujuan cabang pada Bagian 2 juga menyebut keamanan data. Karena itu privasi dan perlindungan data dijadikan persyaratan teknis, bukan sekadar pernyataan.

### Pemetaan terhadap Kriteria Penilaian Preliminary

Guidebook Bagian 15.1 menetapkan enam kriteria dengan total bobot 100 persen.

| Kriteria | Bobot | Strategi Telisik |
|---|---|---|
| Implementasi Agen AI dan Kolaborasi Manusia | 25 persen | Dua belas alat mencakup keempat kategori Bagian 3.2. Perbaikan berkas benar-benar dieksekusi. Rantai fallback antar sumber membuktikan penalaran adaptif. Dua gerbang persetujuan dengan dua peran berbeda |
| Fungsionalitas dan Kualitas Teknis Produk | 20 persen | Pengukuran format, lintas-cek sitasi, dan pemeriksaan angka bersifat deterministik sehingga stabil dan dapat diuji ulang. Lima fitur inti, sesuai batas 3 sampai 5 pada Bagian 9.1 B |
| Identifikasi Masalah dan Nilai Solusi | 20 persen | Satu masalah utama dan satu pelanggan utama sesuai Bagian 20. Triase penggugur dan catatan menunjukkan ketajaman analisis. Cakupan sumber lokal menjawab kebutuhan peneliti Indonesia |
| Arsitektur Sistem dan Rekayasa Teknis | 15 persen | Pustaka aturan disimpan dan dipakai ulang. Antrean dan cache untuk menghormati batas laju API. Pemilihan pustaka mempertimbangkan lisensi |
| Rancangan UI/UX dan Visual Poster | 10 persen | Lima layar inti, tiga status warna, skor kesiapan, tampilan perbedaan berkas, dan pelacak tenggat |
| Potensi Dampak dan Keberlanjutan | 10 persen | Tolok ukur terukur, memori antarversi, pemantauan pascapengajuan, dan roadmap institusi |

### Kesesuaian dengan Ketentuan Produk

Guidebook Bagian 8.1 menetapkan produk harus berupa aplikasi web, mobile, atau desktop yang memiliki antarmuka pengguna dan logika backend, bukan model AI mentah atau command-line prompt. Telisik berbentuk aplikasi web dengan antarmuka di sisi depan dan logika agen di sisi belakang.

### Kesesuaian dengan Ketentuan Orisinalitas

Guidebook Bagian 13.1 menetapkan fitur agen AI harus dibangun atau dikembangkan secara signifikan selama 7 Desember 2026 sampai 6 Januari 2027. Bagian 13.3 menetapkan data pribadi orang lain harus memakai data sintetis atau fiktif, dan pemanfaatan alat bantu AI wajib dideklarasikan.

Telisik memenuhi ketiganya. Seluruh data demo sintetis atau data terbuka. Riwayat commit repositori menjadi bukti periode pengerjaan. Penggunaan alat bantu AI dideklarasikan pada Surat Pernyataan Orisinalitas.

---

## Masalah yang Diselesaikan

### Masalah Utama

Proposal akademik (penelitian, pengabdian masyarakat, pendidikan) sering gugur di seleksi administrasi bukan karena substansi lemah, melainkan karena hal yang sebenarnya bisa diperiksa mesin:

1. **Ketidakpatuhan format.** Panduan menetapkan maksimal 20 halaman, draf penulis 22 halaman. Margin, jenis huruf, dan spasi menyimpang tanpa disadari.
2. **Bagian wajib terlewat.** Panduan mewajibkan Rencana Luaran, lembar pengesahan, atau indikator dampak, draf tidak memuatnya.
3. **Kutipan dan daftar pustaka tidak sinkron.** Ada kutipan di badan teks tanpa entri pustaka, atau entri pustaka yang tidak pernah dikutip (hanya untuk proposal dengan sitasi).
4. **Angka tidak konsisten.** Total anggaran melebihi plafon, jadwal melebihi durasi skema, jumlah anggota melanggar syarat, judul berbeda antara sampul dan abstrak.
5. **Daftar pustaka fiktif.** AI generatif mengarang judul jurnal, atau memakai nomor identitas digital asli yang ternyata milik artikel lain.
6. **Daftar pustaka sudah ditarik.** Artikel ditarik penerbit setelah terbit, tetapi masih beredar dan terlihat resmi.
7. **Referensi lokal dianggap bermasalah.** Banyak jurnal Indonesia tidak terdaftar di Crossref, sehingga pemeriksa yang hanya memakai satu sumber akan menandai referensi sah sebagai tidak ditemukan.

Masalah nomor lima dan enam paling berbahaya karena merusak kredibilitas. Masalah nomor tujuh paling sering membuat peneliti Indonesia kehilangan waktu memeriksa ulang sesuatu yang sebenarnya benar.

### Masalah Khusus per Jenis Proposal

| Jenis | Masalah Khusus |
|---|---|
| **Penelitian** | Metode tidak sesuai panduan, etik penelitian tidak terlampir, luaran tidak terukur |
| **Pengabdian Masyarakat** | Indikator dampak tidak terukur, sasaran masyarakat tidak jelas, rencana kelanjutan tidak ada |
| **Pendidikan** | Capaian pembelajaran tidak sinkron dengan asesmen, RPS tidak lengkap, modul tidak terstruktur |

### Bukti Pendukung

Sesuai guidebook Bagian 9.1 A yang mewajibkan bukti pendukung:

| Jenis Bukti | Sumber |
|---|---|
| Panduan resmi beserta syarat administrasi | Dokumen publik lembaga pemberi dana (LPPM, Kemenristek, dll), dikutip dengan atribusi |
| Wawancara singkat peneliti pemula & dosen muda | 5 sampai 10 orang, dengan persetujuan responden, identitas dianonimkan |
| Uji coba manual | 10 draf dummy per jenis, hitung pelanggaran yang terlewat pemeriksaan manual |
| Uji referensi lokal | 20 referensi, bandingkan hasil satu sumber dengan rantai tiga sumber |
| Data penarikan artikel | Crossref dan Retraction Watch, data terbuka dengan atribusi |

### Batasan Ruang Lingkup

- Hanya **3 jenis proposal akademik formal**: Penelitian, Pengabdian Masyarakat, Pendidikan
- Hanya bahasa Indonesia
- Hanya satu gaya sitasi per pemeriksaan (Pendidikan: sitasi opsional)
- Tidak menilai kelayakan ilmiah/substansi penelitian
- Tidak memutuskan plagiat atau pemalsuan
- Tidak mendukung PDF hasil pindai berupa gambar murni
- Pengukuran format pasti hanya untuk berkas DOCX. Pada PDF, pengukuran bersifat perkiraan dan ditandai demikian

---

## Key Feature

Lima fitur utama, sesuai batas 3 sampai 5 pada guidebook Bagian 9.1 B. Setiap fitur memperdalam kemampuan, bukan menambah jumlah.

### Fitur 1: Pustaka Aturan dan Pengukuran Berkas Asli

Panduan dibaca sekali, diubah menjadi aturan terstruktur, lalu disimpan sebagai pustaka aturan per **jenis proposal**, skema, tahun, dan lembaga. Pemeriksaan berikutnya memakai pustaka yang sama tanpa membaca ulang, sehingga hemat waktu dan mengurangi risiko model mengarang aturan.

Format draf diukur langsung dari berkas, bukan diperkirakan dari teks:

| Aspek | Berkas DOCX | Berkas PDF |
|---|---|---|
| Margin | Dibaca pasti dari pengaturan bagian dokumen | Perkiraan dari posisi teks, ditandai keyakinan rendah |
| Jenis dan ukuran huruf | Dibaca pasti dari gaya dan run | Perkiraan dari metadata huruf |
| Spasi baris | Dibaca pasti | Perkiraan |
| Jumlah halaman | Dibaca dari properti dokumen | Dihitung pasti |
| Penomoran halaman | Dibaca dari pengaturan bagian | Diperiksa dari teks |

Setiap aturan diberi label cara pemeriksaan: pasti, perkiraan, atau perlu bantuan model. Label ini ditampilkan di antarmuka agar pengguna tahu mana yang bisa dipercaya penuh.

### Fitur 2: Pemeriksaan Kepatuhan, Konsistensi, dan Triase Risiko

Tiga pemeriksaan berjalan berdampingan:

**Kepatuhan aturan.** Setiap aturan dari pustaka diuji terhadap draf.

**Lintas-cek sitasi dua arah.** Setiap kutipan di badan teks harus punya entri pustaka, dan setiap entri pustaka harus pernah dikutip. Hasilnya dua daftar: kutipan tanpa pustaka, dan pustaka tanpa kutipan. Pemeriksaan ini deterministik. *Hanya untuk Penelitian & Pengabdian (Pendidikan opsional).*

**Konsistensi angka dan data.** Total anggaran dibandingkan plafon, jadwal dibandingkan durasi skema, jumlah anggota dibandingkan syarat, serta judul dan nama dibandingkan antara sampul, abstrak, dan lampiran.

Setiap temuan menyimpan tiga hal: aturan yang dilanggar, halaman aturan di panduan, dan halaman pelanggaran di draf.

Temuan dipisah menjadi dua kelas:

| Kelas | Arti | Contoh |
|---|---|---|
| Penggugur | Berpotensi menggugurkan pada seleksi administrasi | Lembar pengesahan tidak ada, anggaran melebihi plafon |
| Catatan | Perlu diperbaiki tetapi tidak menggugurkan | Spasi menyimpang, satu entri pustaka tidak dikutip |

Antarmuka menampilkan skor kesiapan, misalnya "3 penggugur, 5 catatan", beserta pelacak tenggat skema. Laporan dapat diekspor sebagai dokumen ber-tanggal.

### Fitur 3: Verifikasi Referensi Berlapis dengan Bukti

Setiap entri pustaka diperiksa bertahap. Jika satu sumber tidak menemukan, agen mencoba sumber berikutnya sebelum menyimpulkan.

```
Crossref  ->  tidak ditemukan
OpenAlex  ->  tidak ditemukan
DOAJ      ->  ditemukan, data cocok
Kesimpulan: Terverifikasi melalui DOAJ
```

Selain keberadaan, sistem memeriksa **kecocokan metadata**: apakah judul, penulis, tahun, dan nama jurnal yang ditulis pengguna benar-benar cocok dengan data pada nomor identitas digital tersebut. Referensi karangan sering memakai identitas asli milik artikel lain, dan hanya pemeriksaan kecocokan yang bisa menangkapnya.

Status penarikan diperiksa dari data pembaruan Crossref, yang memuat informasi penarikan dari penerbit maupun Retraction Watch.

Tiga status dipertahankan:

| Status | Arti | Tampilan |
|---|---|---|
| Terverifikasi | Ditemukan pada salah satu sumber dan metadata cocok | Hijau |
| Perlu Ditinjau | Tidak ditemukan pada semua sumber, atau metadata tidak cocok. Belum tentu palsu | Kuning |
| Bermasalah | Ditemukan, tetapi sudah ditarik oleh penerbit | Merah |

Tidak ditemukan bukan berarti palsu. Sistem tidak memvonis. Hanya manusia yang memutuskan.

*Hanya untuk Penelitian & Pengabdian. Pendidikan: status referensi tidak diterapkan (sitasi opsional).*

### Fitur 4: Perbaikan Tereksekusi dan Persetujuan Dua Peran

Sistem tidak berhenti pada saran. Untuk temuan format yang dapat diperbaiki secara pasti, sistem benar-benar mengubah berkas: margin, jenis dan ukuran huruf, spasi, serta penyeragaman gaya sitasi.

Hasilnya disimpan sebagai **berkas versi baru**. Berkas asli tidak pernah ditimpa. Antarmuka menampilkan perbedaan antara versi lama dan versi baru.

Alur persetujuan melibatkan dua peran:

| Peran | Wewenang |
|---|---|
| Pengusul | Menerima, menolak, atau menyunting setiap usulan perbaikan satu per satu |
| Peninjau, misalnya pembimbing atau ketua tim | Mengotorisasi pembuatan paket dan pengiriman ke pihak luar |

Untuk rujukan pengganti, sistem hanya menampilkan artikel yang sudah diverifikasi keberadaannya ke sumber terbuka. Usulan berupa kerangka atau saran, bukan tulisan jadi milik pihak lain.

### Fitur 5: Memori Versi, Tenggat, dan Pemantauan Pascapengajuan

**Memori antarversi.** Pengguna mengunggah draf v1, v2, v3. Sistem menampilkan progres jumlah temuan, misalnya 12 temuan menjadi 3, dan menandai temuan mana yang sudah beres.

**Pelacak tenggat.** Hitung mundur per skema beserta jumlah penggugur yang belum beres.

**Pemantauan pascapengajuan.** Daftar pustaka yang sudah dikirim disimpan, lalu diperiksa ulang secara berkala. Jika sebuah artikel kemudian ditarik oleh penerbit, pengguna mendapat peringatan. Ini nilai yang tidak bisa diberikan satu percakapan AI biasa.

*Hanya untuk Penelitian & Pengabdian (referensi terverifikasi).*

### Keunggulan Dibanding Solusi Eksisting

| Alat yang Sudah Ada | Yang Bisa Dilakukan | Yang Tidak Bisa Dilakukan |
|---|---|---|
| ChatGPT atau AI generatif biasa | Membaca teks dan memberi saran | Tidak mengukur margin dan huruf dari berkas, lemah pada hitungan anggaran, tidak memeriksa ke sumber resmi secara terprogram, tidak mengeksekusi perbaikan, tidak melacak antarversi |
| Zotero atau Mendeley | Menyimpan dan merapikan referensi | Tidak memeriksa kepatuhan panduan, tidak lintas-cek kutipan terhadap badan teks, tidak memeriksa kecocokan metadata |
| Pemeriksa kemiripan teks | Mengecek kesamaan antar dokumen | Tidak peduli format, angka, atau status penarikan referensi |
| Pemeriksaan manual | Semuanya, jika teliti | Lambat, melelahkan, tidak konsisten, dan tidak meninggalkan jejak yang bisa diaudit |

Celah yang diisi Telisik: belum ada alat yang menggabungkan pengukuran berkas asli, pemeriksaan konsistensi angka, lintas-cek sitasi dua arah, verifikasi referensi berlapis dengan kecocokan metadata, dan perbaikan yang dieksekusi dengan persetujuan dua peran, dalam satu alur yang meninggalkan jejak audit.

---

## Pemenuhan Kriteria Teknis AI Agent

Guidebook Bagian 3 menetapkan empat kriteria teknis wajib.

### Kriteria 1: Beyond Text Generation (Bagian 3.1)

Sistem bukan sekadar antarmuka tanya-jawab yang mengembalikan teks tanpa memicu proses komputasi atau aksi lanjutan.

Pemenuhan: Telisik mengukur margin dan huruf dari isi berkas, menghitung total anggaran, melakukan operasi himpunan pada kutipan dan pustaka, memanggil tiga layanan metadata, menulis berkas DOCX baru yang benar-benar sudah diperbaiki, memperbarui status di basis data, dan mengirim paket. Keluarannya berkas dan perubahan keadaan sistem, bukan hanya kalimat.

### Kriteria 2: Tool Calling dan Action Execution (Bagian 3.2)

Guidebook menyebut empat kategori: memanggil API internal atau eksternal, kueri basis data, membaca atau menulis berkas, dan memicu webhook layanan pihak ketiga.

Dua belas alat Telisik mencakup keempatnya:

| Alat | Fungsi | Kategori Guidebook | Cakupan Jenis |
|---|---|---|---|
| Pembaca dokumen | Mengambil teks dan struktur dari DOCX dan PDF | Membaca berkas | Semua |
| Pengukur format | Membaca margin, huruf, spasi, dan halaman dari berkas | Membaca berkas dan fungsi internal | Semua |
| Penyusun daftar periksa | Mengubah panduan menjadi aturan, memakai pustaka aturan bila sudah ada | Fungsi internal dan kueri basis data | Semua |
| Pemeriksa kepatuhan | Menguji draf terhadap setiap aturan | Fungsi internal | Semua |
| Lintas-cek sitasi | Membandingkan kutipan badan teks dengan entri pustaka dua arah | Fungsi internal | Penelitian, Pengabdian |
| Pemeriksa konsistensi angka | Menghitung anggaran, durasi, jumlah anggota, dan kecocokan judul | Fungsi internal | Semua |
| Penanya Crossref | Verifikasi metadata dan status penarikan | Memanggil API eksternal | Penelitian, Pengabdian |
| Penanya OpenAlex | Sumber kedua bila Crossref tidak menemukan | Memanggil API eksternal | Penelitian, Pengabdian |
| Penanya DOAJ | Sumber ketiga, memperkuat jurnal Indonesia | Memanggil API eksternal | Penelitian, Pengabdian |
| Pencari pengganti terverifikasi | Mencari artikel setara yang sudah dipastikan ada | Memanggil API eksternal | Penelitian, Pengabdian |
| Penulis perbaikan dan penyimpan versi | Menulis berkas baru dan mencatat temuan tanpa menimpa berkas asli | Menulis berkas dan kueri basis data | Semua |
| Pengirim paket | Mengirim surel berisi berkas final melalui layanan pihak ketiga | Memicu webhook layanan pihak ketiga | Semua |

Satu penjadwal bertugas memanggil ulang Penanya Crossref untuk pemantauan pascapengajuan (Penelitian & Pengabdian).

### Kriteria 3: Reasoning dan Task Decomposition (Bagian 3.3)

Agen menerima instruksi tingkat tinggi, memecahnya menjadi tahapan kerja, dan mengeksekusinya secara berurutan atau adaptif.

Pengguna cukup menulis satu kalimat tujuan. Agen menyusun rencana kerja dan menampilkannya di layar. Empat percabangan berikut membuktikan eksekusi adaptif:

| Kondisi | Percabangan yang diambil agen |
|---|---|
| Pustaka aturan untuk skema tersebut sudah tersimpan | Lewati ekstraksi panduan, langsung pakai aturan yang ada |
| Berkas berformat DOCX | Ambil jalur pengukuran pasti. Jika PDF, ambil jalur perkiraan dan tandai keyakinan rendah |
| Referensi tidak ditemukan di Crossref | Lanjut ke OpenAlex, lalu DOAJ, baru tandai Perlu Ditinjau bila semuanya gagal |
| Tidak ada temuan berkelas penggugur | Lewati pencarian rujukan pengganti, langsung susun laporan dan ajukan persetujuan |
| Jenis proposal Pendidikan | Lewati verifikasi referensi & lintas-cek sitasi, fokus format & angka |

Rencana kerja tidak selalu sama untuk setiap proyek. Inilah yang membedakan agen dari alur tetap.

### Kriteria 4: Human-in-the-Loop (Bagian 3.4)

Sistem wajib mempunyai gerbang persetujuan. Manusia menentukan tujuan akhir dan memvalidasi keputusan kritis sebelum tindakan dieksekusi permanen. Guidebook menyebut tiga contoh tindakan kritis: otorisasi transaksi, modifikasi data sensitif, dan pemicu aksi eksternal berisiko.

Telisik memiliki satu titik persetujuan data dan dua gerbang persetujuan tindakan:

| Titik | Apa yang Divalidasi | Kategori |
|---|---|---|
| Persetujuan pemrosesan data | Pengguna menyetujui secara eksplisit sebelum berkas diproses, dengan kebijakan privasi yang bisa dibaca | Persyaratan perlindungan data pribadi |
| Gerbang 1, per temuan dan perbaikan | Pengusul menerima, menolak, atau menyunting setiap usulan satu per satu | Modifikasi data sensitif, yaitu isi dokumen akademik pengguna |
| Gerbang 2, otorisasi pengiriman | Peninjau mengotorisasi pembuatan paket dan pengiriman setelah melihat perbedaan versi | Pemicu aksi eksternal berisiko, tidak dapat ditarik kembali |

Alasan gerbang ini bukan formalitas:

- Gerbang 1 ada karena sumber metadata tidak mencakup semua literatur, dan pengukuran pada PDF bersifat perkiraan. Jika sistem langsung menghapus atau mengubah tanpa validasi, ia justru merusak proposal pengguna.
- Gerbang 2 ada karena mengirim berkas ke pihak luar tidak bisa dibatalkan, dan reputasi pengguna yang dipertaruhkan. Memisahkan pengusul dan peninjau membuat kendali manusia benar-benar teruji, bukan satu tombol.

---

## Batasan Klaim, Privasi, dan Keamanan

Bagian ini adalah persyaratan kerja tim, bukan pilihan fitur. Ditujukan untuk memenuhi tujuan cabang pada guidebook Bagian 2 tentang keamanan data, serta ketentuan Bagian 13.3 tentang data pribadi.

**Catatan.** Ini panduan kerja tim, bukan nasihat hukum. Teks peraturan dapat berubah, jadi periksa versi terbaru sebelum pengumpulan.

### Dasar Acuan

| Acuan | Relevansi bagi Telisik |
|---|---|
| Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi | Proposal memuat nama, nomor identitas dosen, surel, dan institusi |
| Undang-Undang Nomor 28 Tahun 2014 tentang Hak Cipta | Proposal adalah karya tulis milik penulisnya |
| Peraturan Menteri Pendidikan, Kebudayaan, Riset, dan Teknologi Nomor 39 Tahun 2021 tentang Integritas Akademik | Keputusan plagiat adalah wewenang pihak berwenang, bukan alat otomatis |
| Undang-Undang Informasi dan Transaksi Elektronik, Nomor 11 Tahun 2008 beserta perubahannya, terakhir Nomor 1 Tahun 2024 | Kewajiban sistem elektronik yang aman dan andal |
| Surat Edaran Menteri Komunikasi dan Informatika Nomor 9 Tahun 2023 tentang Etika Kecerdasan Artifisial | Pedoman transparansi dan akuntabilitas, bersifat pedoman bukan undang-undang |

### Persyaratan yang Harus Dipenuhi Sebelum Rilis

**Perlindungan data**

- [ ] Kotak persetujuan eksplisit saat unggah, tidak dicentang otomatis
- [ ] Halaman Kebijakan Privasi tersedia dan mudah dibaca
- [ ] Masa simpan ditetapkan, dengan penghapusan otomatis dan tombol hapus mandiri
- [ ] Pengguna dapat melihat, memperbaiki, menghapus data, dan menarik persetujuan
- [ ] Satu pengguna tidak dapat membuka berkas pengguna lain
- [ ] Koneksi HTTPS, kata sandi disimpan sebagai hash, batas percobaan masuk
- [ ] Validasi jenis dan ukuran berkas unggahan
- [ ] Tidak ada data pribadi pada log atau pesan galat yang terlihat publik

**Kerahasiaan dan hak cipta**

- [ ] Pernyataan di antarmuka: proposal Anda tidak dipakai untuk melatih model AI — hanya benar pada jalur penyedia berbayar (`LLM_DATA_POLICY=no_training`); jalur gratis `synthetic_only` hanya untuk data dummy
- [x] Ketentuan penyimpanan data pada penyedia model AI sudah dibaca dan dicatat (12 Des 2026, `PLAN.md` §4.1)
- [ ] Proposal pengguna tidak dimasukkan ke basis data pembanding kemiripan
- [ ] Panduan tidak disalin utuh ke repositori publik, cukup tautan dan ringkasan aturan dengan atribusi
- [ ] Usulan teks berupa kerangka atau saran, bukan salinan karya pihak lain

**Batas klaim**

- [ ] Semua temuan memakai bahasa indikasi, bukan vonis
- [ ] Referensi tidak ditemukan ditulis "Perlu Ditinjau", bukan "palsu"
- [ ] Artikel ditarik ditulis "ditarik oleh penerbit", tanpa menuduh penulis
- [ ] Penafian tampil di setiap laporan: "Hasil ini alat bantu pemeriksaan awal, bukan keputusan resmi lembaga pemberi dana atau kampus"
- [ ] Tidak ada janji "dijamin lolos", "bebas plagiat", atau "pengganti pemeriksa resmi"

**Keamanan operasional**

- [ ] Tidak ada kunci API, kata sandi, atau token di repositori maupun riwayat commit
- [ ] Jejak audit mencatat siapa menyetujui apa dan kapan, tanpa memuat isi proposal
- [ ] Antrean dan jeda untuk menghormati batas laju layanan pihak ketiga
- [ ] Tidak ada pengikisan data yang melanggar ketentuan situs sumber

**Etika riset tim**

- [ ] Persetujuan responden wawancara terdokumentasi, responden boleh berhenti kapan saja
- [ ] Identitas responden dianonimkan dalam proposal lomba
- [ ] Tidak ada draf proposal asli milik orang lain di demo atau repositori publik

---

## Tech Stack

| Lapisan | Teknologi | Alasan Pemilihan |
|---|---|---|
| Backend | FastAPI (Python) | Ekosistem pengolahan dokumen paling matang. Framework agen AI juga Python-first. tercepat untuk tenggat empat minggu |
| Frontend | Next.js (React) | Dokumentasi melimpah, mudah mencari bantuan, deploy instan ke Vercel |
| Basis data | PostgreSQL via Supabase | Gratis, stabil, cocok untuk pustaka aturan dan jejak audit |
| Orkestrasi agen | LangGraph | Mekanisme jeda dan persetujuan bawaan, sesuai kebutuhan dua gerbang |
| Pembaca PDF | pdfplumber | Lisensi longgar, cukup untuk teks dan jumlah halaman |
| Pembaca dan penulis DOCX | python-docx | Margin, huruf, dan spasi dapat dibaca dan diubah secara pasti |
| Pencocokan metadata | rapidfuzz | Kemiripan judul dan penulis untuk uji kecocokan referensi |
| Model AI | Akan ditentukan | Diputuskan sendiri oleh tim, dengan syarat ketentuan penyimpanan datanya sudah diperiksa |
| Deployment frontend | Vercel | Sesuai bukti deployment yang diterima Bagian 11.3 |
| Deployment backend | Railway | Gratis untuk skala kecil, mudah untuk FastAPI |

**Catatan lisensi yang mengubah keputusan teknis.** PyMuPDF berlisensi AGPL, yang dapat membawa kewajiban membuka kode pada repositori publik. Karena itu Telisik memakai pdfplumber dan python-docx. Keputusan ini sekaligus menjadi bahan jawaban saat juri bertanya soal ketepatan pemilihan pustaka.

**Catatan kinerja.** Hambatan utama ada di panggilan API eksternal dan model AI, bukan kecepatan bahasa backend. Karena itu pemilihan didasarkan pada kecepatan pengembangan dan kematangan ekosistem, bukan bahasa yang lebih cepat.

Versi spesifik setiap dependency akan dicantumkan setelah struktur repositori final, sesuai Bagian 9.1 C butir 4.

### Layanan Pihak Ketiga

| Layanan | Kegunaan | Catatan | Cakupan |
|---|---|---|---|
| Crossref REST API | Verifikasi metadata dan status penarikan | Terbuka tanpa kunci. Sertakan surel kontak agar masuk jalur dengan batas lebih longgar. Hormati batas laju, terapkan cache dan antrean | Penelitian, Pengabdian |
| OpenAlex | Sumber metadata kedua | API terbuka. Ketentuan akses terbaru perlu dikonfirmasi tim | Penelitian, Pengabdian |
| DOAJ | Sumber ketiga, memperkuat jurnal Indonesia | API terbuka. Batas laju perlu dikonfirmasi tim | Penelitian, Pengabdian |
| Retraction Watch via Crossref | Data penarikan artikel | Wajib atribusi sesuai ketentuan | Penelitian, Pengabdian |
| Layanan surel transaksional | Pengiriman paket setelah otorisasi | Gunakan mode pengujian dengan penerima fiktif atau kotak uji milik tim | Semua |
| Penyedia model AI | Penalaran agen | Periksa ketentuan penyimpanan dan pelatihan data | Semua |

Garuda tidak dipakai karena tidak menyediakan API resmi, dan pengikisan data berpotensi melanggar ketentuan situs.

---

## System Prerequisites

| Kebutuhan | Versi Minimal |
|---|---|
| Python | 3.11 |
| Node.js | 20 LTS |
| PostgreSQL | 15 |
| Git | 2.40 |

Sistem operasi yang didukung: Linux, macOS, dan Windows. Proyek dikembangkan dan diuji utama pada Linux.

---

## Variabel Lingkungan

Salin `.env.example` menjadi `.env`, lalu isi nilainya. Berkas `.env` tidak boleh di-commit karena repositori ini publik, sesuai Bagian 11.1.

| Variabel | Fungsi | Contoh Nilai |
|---|---|---|
| DATABASE_URL | String koneksi PostgreSQL | postgresql://user:password@host:5432/telisik |
| LLM_API_KEY | Kunci API penyedia model AI | isi_dengan_kunci_anda |
| LLM_MODEL | Nama model AI yang dipakai | diisi setelah model ditentukan |
| CROSSREF_MAILTO | Surel kontak pada permintaan Crossref | tim@example.com |
| OPENALEX_MAILTO | Surel kontak pada permintaan OpenAlex | tim@example.com |
| EMAIL_API_KEY | Kunci layanan pengiriman surel | isi_dengan_kunci_anda |
| EMAIL_FROM | Alamat pengirim paket pengajuan | noreply@example.com |
| DATA_RETENTION_DAYS | Masa simpan berkas dan hasil sebelum hapus otomatis | 7 |
| NEXT_PUBLIC_API_URL | URL backend yang dipanggil frontend | http://localhost:8000 |

Catatan: daftar ini templat awal dan disesuaikan dengan implementasi akhir.

---

## Getting Started

Catatan: nama folder dan perintah di bawah adalah templat dan disesuaikan dengan struktur repositori final.

1. Kloning repositori.

```bash
git clone <url-repositori>
cd telisik
```

2. Siapkan basis data PostgreSQL, lalu isi `DATABASE_URL` pada `.env`. Perintah migrasi ditambahkan setelah skema final.

3. Jalankan backend.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

4. Jalankan frontend pada terminal lain.

```bash
cd frontend
npm install
npm run dev
```

5. Buka `http://localhost:3000` dan masuk memakai akun pada bagian Demo Credential.

---

## Usage Example

1. Pengguna masuk memakai akun demo pada layar Beranda.
2. Pengguna klik Buat Proyek, memilih **jenis proposal** (Penelitian / Pengabdian Masyarakat / Pendidikan), skema, dan memberi nama proyek.
3. Pengguna menyetujui kotak persetujuan pemrosesan data setelah membaca Kebijakan Privasi.
4. Pengguna mengunggah dua berkas: panduan dan draf proposal.
5. Pengguna menulis tujuan dengan bahasa biasa:

```
Periksa proposal saya terhadap panduan ini. Pastikan semua pustaka saya nyata dan masih valid. Saya mau kirim lusa.
```

6. Layar Ruang Kerja menampilkan rencana kerja agen. Jika pustaka aturan skema itu sudah ada, agen melewatkan ekstraksi dan langsung memakai aturan tersimpan.
7. Agen mengukur format, memeriksa kepatuhan, melakukan lintas-cek sitasi (Penelitian & Pengabdian), dan menghitung konsistensi angka. Setiap temuan menunjuk halaman aturan dan halaman pelanggaran.
8. Agen memverifikasi referensi (Penelitian & Pengabdian). Panel alat memperlihatkan rantai fallback, misalnya Crossref gagal, OpenAlex gagal, DOAJ berhasil. Satu referensi ditandai merah karena sudah ditarik, satu kuning karena metadata tidak cocok.
9. Skor kesiapan muncul, misalnya "3 penggugur, 5 catatan", bersama pelacak tenggat.
10. Pengusul meninjau usulan perbaikan satu per satu pada layar Gerbang Persetujuan, lalu melihat perbedaan berkas versi lama dan versi baru.
11. Peninjau mengotorisasi pengiriman. Sistem menyimpan versi baru sebagai berkas terpisah dan mengirim paket ke alamat uji.
12. Pengguna melihat jejak audit dan progres antarversi pada layar Riwayat.

---

## Demo Credential

Akun demo disediakan agar juri dapat menguji tanpa hambatan otorisasi, sesuai Bagian 11.2.

| Atribut | Nilai |
|---|---|
| URL Aplikasi | akan diisi setelah deployment |
| Surel Demo Pengusul | pengusul@telisik.example |
| Surel Demo Peninjau | peninjau@telisik.example |
| Kata Sandi Demo | akan diisi sebelum pengumpulan |

Seluruh data demo sintetis. Penerima surel demo adalah kotak uji milik tim, bukan alamat orang lain.

Tautan preview pada QR Code poster harus dapat diakses tanpa login dan aktif minimal sampai 19 Januari 2027, sesuai Bagian 5.3 dan 14.2. Karena itu aplikasi perlu menyediakan satu rute pratinjau baca-saja yang tidak meminta masuk.

---

## Alur Kerja Sistem

Alur sesuai saran guidebook Bagian 22.2.

```
Pengguna menyetujui pemrosesan data dan memberikan tujuan
         |
Agen memecah pekerjaan menjadi sub-tugas (termasuk pilih ruleset per jenis proposal)
         |
Agen memanggil alat, API, dan basis data
         |
Jika sumber gagal, agen mencoba sumber berikutnya
         |
Sistem mengolah hasil dan menyusun temuan berkelas
         |
Agen mengajukan perbaikan untuk validasi pengusul
         |
Pengusul menerima atau menolak satu per satu
         |
Peninjau mengotorisasi pembuatan paket dan pengiriman
         |
Sistem hanya melanjutkan tindakan yang disetujui
         |
Jejak audit dicatat tanpa memuat isi proposal
```

Ketentuan video menurut Bagian 12: durasi 90 detik sampai 3 menit, resolusi minimal 720p, satu take berkelanjutan tanpa potongan yang menyembunyikan kegagalan, dan dapat diakses sampai 19 Januari 2027.

Konten wajib berurutan: alur pengguna inti, eksekusi agen secara nyata, tool calling, pemanggilan API atau kueri basis data yang terlihat, dan titik kendali manusia sebelum aksi kritis.

Momen yang paling layak ditonjolkan dalam video: rantai fallback antar sumber, satu referensi dengan nomor identitas asli tetapi metadata tidak cocok, satu referensi yang sudah ditarik, dan berkas yang benar-benar berubah setelah otorisasi.

---

## Tolok Ukur Keberhasilan

Sesuai guidebook Bagian 9.1 E yang mewajibkan tolok ukur dan manfaat terukur.

| Tolok Ukur | Cara Mengukur | Target |
|---|---|---|
| Akurasi pengukuran format DOCX | Bandingkan hasil sistem dengan nilai yang tertulis di berkas, pada 10 draf uji per jenis | Cocok seluruhnya |
| Ketepatan lintas-cek sitasi | 20 entri uji dengan kasus kutipan tanpa pustaka dan sebaliknya (Penelitian & Pengabdian) | Terdeteksi seluruhnya |
| Ketepatan pemeriksaan angka | 5 draf uji per jenis dengan anggaran melebihi plafon dan durasi menyimpang | Terdeteksi seluruhnya |
| Deteksi ketidakcocokan metadata | 3 referensi uji yang memakai identitas asli milik artikel lain | Ketiganya tertandai |
| Penurunan kuning palsu untuk referensi lokal | Bandingkan hasil Crossref saja dengan rantai tiga sumber pada 20 referensi | Penurunan minimal 30 persen |
| Waktu pemeriksaan | Draf 25 halaman, bandingkan dengan waktu pemeriksaan manual | Di bawah 3 menit |
| Progres antarversi | Unggah v1, v2, v3 dengan perbaikan bertahap | Jumlah temuan menurun dan tercatat |
| Kepatuhan kendali manusia | Telusuri jejak audit | Nol aksi permanen tanpa persetujuan |
| Ruleset load time | Pilih jenis proposal → ruleset termuat | < 500ms |

---

## Batasan Teknis dan Saran Penyempurnaan

Sesuai guidebook Bagian 9.1 F.

| Batasan | Penjelasan | Saran Penyempurnaan |
|---|---|---|
| Pengukuran PDF bersifat perkiraan | Margin dan huruf pada PDF hanya dapat diperkirakan dari posisi dan metadata teks | Arahkan pengguna mengunggah DOCX. Tambahkan ambang toleransi dan label keyakinan pada hasil |
| Cakupan sumber metadata terbatas | Buku, prosiding kecil, dan sebagian jurnal lokal tidak terdaftar di sumber mana pun | Pertahankan status Perlu Ditinjau. Tambahkan sumber lain yang menyediakan API resmi |
| Tidak menilai substansi ilmiah | Sistem hanya memeriksa kepatuhan, konsistensi, dan keaslian | Tetap libatkan pembimbing dan pereviu manusia untuk penilaian substansi |
| PDF hasil pindai tidak didukung | Berkas gambar murni tidak memuat teks | Tambahkan pengenalan karakter optik pada fase berikutnya |
| Perbaikan otomatis terbatas pada format | Sistem tidak menulis ulang isi penelitian | Perluasan terbatas pada penataan bagian, tetap dengan persetujuan per butir |
| Batas laju layanan pihak ketiga | Permintaan berlebihan dapat ditolak | Antrean, cache pustaka aturan, dan jeda adaptif |
| Masa simpan data terbatas | Konsekuensi kebijakan privasi, memori versi hanya tersedia selama masa simpan | Beri tahu pengguna sebelum berkas kedaluwarsa, dan sediakan unduh mandiri |
| Pendidikan: sitasi opsional | Tidak semua proposal pendidikan butuh daftar pustaka | UI menonaktifkan verifikasi referensi & lintas-cek sitasi otomatis untuk jenis ini |

---

## Roadmap Pascakompetisi

Sesuai guidebook Bagian 9.1 E tentang rencana pengembangan setelah kompetisi.

| Fase | Rencana | Nilai |
|---|---|---|
| 1 | Perluasan gaya sitasi dan skema lain untuk 3 jenis proposal | Menjangkau lebih banyak lembaga |
| 2 | Mode institusi untuk LPPM, memeriksa banyak proposal dengan satu panduan dan menghasilkan ringkasan kesiapan | Skalabilitas dan dampak institusional |
| 3 | Peran ketiga, pereviu internal institusi, dan integrasi repositori kampus | Alur persetujuan yang lebih nyata |
| 4 | Matriks keterlacakan tujuan, metode, luaran, dan anggaran | Pemeriksaan struktur yang lebih dalam, tetap tanpa menilai substansi |
| 5 | Pengenalan karakter optik dan dukungan bahasa tambahan | Memperluas jenis berkas yang dapat diperiksa |
| 6 | Pemantauan penarikan berkala skala besar dengan pemberitahuan surel | Nilai berkelanjutan pascapengajuan |

Fase 2 dan seterusnya tidak dibangun selama periode kompetisi. Pada proposal dan poster, fase ini ditampilkan sebagai rancangan, bukan fungsi yang diklaim sudah berjalan.

---

## Rencana Pengerjaan dan Pembagian Peran

Sesuai guidebook Bagian 9.1 D.

| Minggu | Tanggal | Fokus |
|---|---|---|
| 1 | 7 sampai 13 Desember 2026 | Kontrak API, skema basis data, keputusan model AI, data dummy minimal, uji coba Crossref dan OpenAlex, persetujuan responden wawancara |
| 2 | 14 sampai 20 Desember 2026 | Pengukuran DOCX dan PDF, pustaka aturan, lintas-cek sitasi, pemeriksaan angka. Frontend layar Beranda, Buat Proyek (dropdown jenis proposal), dan Ruang Kerja |
| 3 | 21 sampai 27 Desember 2026 | Rantai verifikasi tiga sumber, kecocokan metadata, status penarikan, triase dan skor kesiapan. Ruleset PKM & Pendidikan. Frontend Gerbang Persetujuan dan Riwayat |
| 4 | 28 Desember 2026 sampai 3 Januari 2027 | Perbaikan tereksekusi dan tampilan perbedaan, dua peran persetujuan, memori versi, pemantauan pascapengajuan. Pengujian menyeluruh 3 jenis, deployment, proposal, poster, video |
| 5 | 4 sampai 6 Januari 2027 | Verifikasi tautan dan berkas, daftar periksa privasi dan keamanan, surat orisinalitas, pengumpulan sebelum 6 Januari pukul 23.59 WIB |

Prioritas pengerjaan mengikuti tiga tingkat:

| Tingkat | Isi | Perlakuan |
|---|---|---|
| Inti | Pengukuran berkas, pustaka aturan, lintas-cek sitasi, pemeriksaan angka, verifikasi Crossref dan OpenAlex, kecocokan metadata, triase, perbaikan tereksekusi, dua gerbang persetujuan, memori versi | Wajib selesai |
| Pendukung | DOAJ sebagai sumber ketiga, pelacak tenggat, pemantauan pascapengajuan, ekspor laporan ber-tanggal, ruleset PKM & Pendidikan | Dikerjakan setelah inti stabil |
| Roadmap | Mode institusi, matriks keterlacakan, peran ketiga, pengenalan karakter optik | Tidak dibangun, cukup rancangan |

Catatan pembekuan: target pembekuan fitur 30 Desember 2026 adalah target internal tim untuk menyisakan waktu pengujian. Pembekuan resmi menurut Bagian 5.1 dan 14.1 berlaku pada 6 Januari 2027 pukul 23.59 WIB.

### Pembagian Peran

| Anggota | Peran | Tanggung jawab utama |
|---|---|---|
| Anggota 1 (APIP) | Lead Developer dan AI Engineer | Backend dan agen AI, meliputi tool calling, penalaran, dua gerbang persetujuan, LangGraph. Pengukuran berkas, lintas-cek sitasi, pemeriksaan angka, integrasi tiga sumber metadata. Basis data. Deploy backend. README. Bagian teknis proposal. Data dummy |
| Anggota 2 (TEGUH) | Frontend Developer dan UI/UX Designer | Lima layar Next.js, tampilan perbedaan berkas, skor kesiapan, pelacak tenggat, dropdown jenis proposal. Integrasi backend. Deploy frontend. Poster. Penulis utama proposal. Riset dan wawancara dengan persetujuan responden |
| Anggota 3 dan 4 (nama belum diisi) | Video Producer dan Quality Assurance | Video dan skenarionya. Pitch deck Final. Pengujian ujung ke ujung 3 jenis. Pemeriksaan daftar periksa privasi dan keamanan. Verifikasi deployment, akun demo dua peran, dan seluruh tautan. Surat orisinalitas |

Seluruh anggota yang mempresentasikan karya pada Final wajib mampu menjelaskan kode sumber, alur fitur, arsitektur, dan logika agen secara mendalam, sesuai Bagian 14.5.

---

## Lisensi dan Acknowledgments

### Lisensi

Hak kekayaan intelektual atas karya tetap menjadi milik tim sesuai guidebook Bagian 13.3. Sebelum lisensi terbuka ditentukan setelah kompetisi, seluruh hak atas kode dipegang tim.

Inventaris lisensi dependency utama, diperlukan untuk pitch deck Final sesuai Bagian 14.3:

| Pustaka atau Layanan | Lisensi yang Dipahami | Status |
|---|---|---|
| FastAPI | MIT | Perlu konfirmasi versi terpasang |
| Next.js dan React | MIT | Perlu konfirmasi |
| LangGraph | MIT | Perlu konfirmasi |
| pdfplumber | MIT | Perlu konfirmasi |
| python-docx | MIT | Perlu konfirmasi |
| rapidfuzz | MIT | Perlu konfirmasi |
| PostgreSQL | PostgreSQL License | Perlu konfirmasi |
| PyMuPDF | AGPL atau lisensi komersial | Tidak dipakai, dihindari karena kewajiban lisensi |
| Data Crossref | Terbuka untuk metadata | Perlu konfirmasi ketentuan pemakaian |
| Data Retraction Watch | Terbuka, wajib atribusi | Perlu konfirmasi teks lisensi |
| OpenAlex | Data terbuka | Perlu konfirmasi ketentuan terbaru |
| DOAJ | API terbuka | Perlu konfirmasi ketentuan terbaru |

Kolom status wajib diisi lengkap sebelum pengumpulan. Lisensi tidak boleh ditebak.

### Acknowledgments

- Crossref REST API untuk verifikasi metadata artikel ilmiah yang gratis dan terbuka. Dokumentasi: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- Retraction Watch Database untuk data penarikan artikel yang didistribusikan melalui Crossref. Dokumentasi: https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/
- OpenAlex sebagai sumber metadata terbuka pelengkap.
- DOAJ sebagai sumber metadata jurnal akses terbuka, khususnya jurnal Indonesia.
- Google Developer Group on Campus IPB University sebagai penyelenggara Tech League 2026.

### Deklarasi

Penggunaan alat bantu AI dalam pengembangan akan dideklarasikan pada Surat Pernyataan Orisinalitas sesuai Bagian 13. Seluruh data demo sintetis atau data terbuka. Seluruh kutipan, data, aset, dan pustaka pihak ketiga mencantumkan sumber dengan jelas.

---

## Glosarium

| Istilah | Arti |
|---|---|
| Agen AI | Program yang menerima tujuan, menyusun langkah, dan bekerja memakai alat |
| Tool calling | Kemampuan agen memanggil fungsi, API, atau basis data secara terprogram |
| Human-in-the-loop | Titik persetujuan manusia sebelum tindakan kritis dieksekusi |
| API | Antarmuka yang memungkinkan satu program meminta layanan program lain |
| DOCX | Format berkas dokumen Word yang strukturnya dapat dibaca dan diubah program |
| PDF | Format berkas dokumen siap cetak |
| DOI | Nomor identitas unik untuk artikel ilmiah, seperti nomor KTP artikel |
| Crossref | Lembaga pencatat metadata artikel ilmiah beserta nomor identitasnya |
| OpenAlex | Basis data terbuka metadata karya ilmiah |
| DOAJ | Direktori jurnal akses terbuka |
| Retracted | Artikel yang ditarik oleh penerbit setelah terbit |
| Penggugur | Temuan yang berpotensi menggugurkan proposal pada seleksi administrasi |
| Lintas-cek dua arah | Memeriksa kutipan terhadap pustaka dan pustaka terhadap kutipan |
| RAB | Rencana anggaran biaya |
| LPPM | Lembaga Penelitian dan Pengabdian Masyarakat di perguruan tinggi |
| AGPL | Lisensi perangkat lunak yang dapat mewajibkan pembukaan kode sumber |
| MIT | Lisensi perangkat lunak yang longgar |
| Proposal Penelitian | Pengajuan rencana penelitian untuk mengkaji suatu masalah |
| Proposal Pengabdian Masyarakat | Rencana kegiatan yang bertujuan memberikan manfaat kepada masyarakat |
| Proposal Pendidikan | Pengajuan program atau kegiatan di bidang pendidikan |

---

## Dasar Hukum Proposal Fiktif (Referensi)

Bagian ini bersifat **referensi hukum** untuk tim dan pengguna, **bukan** aturan yang dieksekusi agen. Telisik **tidak** memeriksa atau memutuskan apakah proposal "fiktif" menurut definisi pidana. Telisik hanya memeriksa kepatuhan administratif (format, sitasi, angka, referensi).

Sumber: `REVISI/BAHAN ATURAN TENTANG PROPOSAL.md`

### 1. Jika Menyangkut Keuangan Negara / Daerah (Dana Desa, Bansos, Hibah, APBN/APBD)

Jika proposal fiktif diajukan untuk mencairkan dana milik pemerintah, pelaku akan dijerat dengan **Undang-Undang Tindak Pidana Korupsi (UU Tipikor)**, yaitu **UU No. 31 Tahun 1999 jo. UU No. 20 Tahun 2001**.

- **Pasal 2 ayat (1):** Setiap orang yang secara melawan hukum memperkaya diri sendiri, orang lain, atau suatu korporasi yang dapat merugikan keuangan negara atau perekonomian negara. _(Ancaman pidana: penjara minimal 4 tahun dan maksimal 20 tahun, atau seumur hidup)._
- **Pasal 3:** Setiap orang yang dengan tujuan menguntungkan diri sendiri atau orang lain atau suatu korporasi, menyalahgunakan kewenangan, kesempatan, atau sarana yang ada padanya karena jabatan atau kedudukan yang dapat merugikan keuangan negara. _(Ancaman pidana: penjara minimal 1 tahun dan maksimal 20 tahun)._
- **Pasal 9:** Pegawai negeri atau penyelenggara negara yang sengaja memalsukan buku-buku atau daftar-daftar yang khusus untuk pemeriksaan administrasi (termasuk laporan pertanggungjawaban fiktif).

### 2. Jika Menyangkut Pihak Swasta, Perusahaan, atau Perorangan

Jika proposal fiktif diajukan kepada perusahaan swasta, investor, sponsor acara, atau perorangan (tidak melibatkan keuangan negara), pelaku dijerat dengan **Kitab Undang-Undang Hukum Pidana (KUHP)**—baik KUHP lama maupun **UU No. 1 Tahun 2023 (KUHP Baru)** yang berlaku mulai 2026:

- **Tindak Pidana Penipuan:**
  - **Pasal 378 KUHP Lama / Pasal 492 UU No. 1 Tahun 2023:** Menggerakkan orang lain untuk menyerahkan suatu barang atau memberi utang dengan memakai nama palsu, martabat palsu, tipu muslihat, atau rangkaian kebohongan (dalam hal ini isi proposal yang direkayasa). _(Ancaman pidana: penjara maksimal 4 tahun)._
- **Tindak Pidana Pemalsuan Surat:**
  - **Pasal 263 KUHP Lama / Pasal 391 UU No. 1 Tahun 2023:** Membuat surat palsu atau memalsukan surat (seperti memalsukan tanda tangan pejabat, kop surat instansi, stempel, atau kuitansi pendukung dalam proposal) yang dapat menimbulkan suatu hak atau perikatan dan dapat mendatangkan kerugian. _(Ancaman pidana: penjara maksimal 6 tahun)._

### 3. Jika Proposal Dikirimkan Melalui Media Elektronik / Online

Apabila proposal fiktif tersebut dibuat, disebarkan, atau diajukan secara digital (melalui email, situs web palsu, atau aplikasi) untuk mengelabui korban, pelaku juga dapat dijerat dengan **Undang-Undang Informasi dan Transaksi Elektronik (UU ITE)**, yaitu **UU No. 11 Tahun 2008 sebagaimana diubah terakhir dengan UU No. 1 Tahun 2024**:

- **Pasal 35 jo. Pasal 51 ayat (1):** Setiap orang dengan sengaja dan tanpa hak atau melawan hukum melakukan manipulasi, penciptaan, perubahan, penghilangan, atau pengrusakan Informasi Elektronik dan/atau Dokumen Elektronik dengan tujuan agar dokumen tersebut dianggap seolah-olah data yang otentik. _(Ancaman pidana: penjara maksimal 12 tahun dan/atau denda maksimal Rp12 miliar)._
- **Pasal 28 ayat (1) jo. Pasal 45A ayat (1):** Menyebarkan berita bohong dan menyesatkan yang mengakibatkan kerugian konsumen dalam transaksi elektronik.

### 4. Jika Dana Hasil Proposal Fiktif Disamarkan (Pencucian Uang)

Apabila dana hasil pencairan proposal fiktif tersebut dialihkan, ditransfer, dibelanjakan aset, atau disembunyikan asal-usulnya, pelaku dapat dikenakan pasal berlapis dengan **UU No. 8 Tahun 2010 tentang Pencegahan dan Pemberantasan Tindak Pidana Pencucian Uang (UU TPPU)** (Pasal 3, 4, atau 5) dengan ancaman pidana penjara hingga 20 tahun.

---

**Catatan Penting:** Telisik **bukan** alat deteksi kejahatan. Telisik adalah asisten kepatuhan administratif. Keputusan apakah proposal melanggar hukum pidana sepenuhnya menjadi wewenang penegak hukum dan pengadilan. Telisik hanya membantu pengguna memastikan proposal mereka memenuhi syarat administrasi sebelum pengajuan.

---

Dokumen ini disusun 8 Desember 2026, direvisi 11 Desember 2026, direvisi ke-2 17 Desember 2026 sebagai dasar pengembangan Telisik untuk Tech League 2026 Software Development Competition. Untuk keputusan final mengenai jadwal dan ketentuan teknis, periksa Dashboard Peserta dan kanal resmi panitia.
