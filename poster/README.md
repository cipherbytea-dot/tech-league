# Contoh Poster Telisik — Tech League 2026

Delapan konsep poster 4:5 (1080×1350 dan master 2160×2700) untuk Tim **Besoq Aza**.
Semua tangkapan layar berasal dari aplikasi live dengan data demo sintetis.

## Hasil

| Konsep | Berkas | Sudut pandang |
|---|---|---|
| A — Lembar Preflight | `contoh/A-lembar-preflight-1080x1350.png` | Editorial kertas arsip: judul besar, layar Persetujuan Final, lima fitur utama |
| B — Rantai Bukti | `contoh/B-rantai-bukti-1080x1350.png` | Arsitektur: graf LangGraph lima tahap, jeda Persetujuan Final, tiga status referensi |
| C — Dari 3 ke 0 | `contoh/C-dari-3-ke-0-1080x1350.png` | Sebelum–sesudah: split merah/hijau v2 → v3 dengan bukti baris diff |
| D — Hibrida 3 ke 0 + Rantai Bukti | `contoh/D-hibrida-3-ke-0-1080x1350.png` | Hook "3 penggugur ke 0" (C) di atas, graf LangGraph 12 alat kanonik + `interrupt()` (B) di tengah, bukti diff Persetujuan Final (C) di bawah; seimbang untuk juri Preliminary dan voting Favorit |
| E — Ilustrasi + Rantai Bukti | `contoh/E-ilustrasi-rantai-bukti-1080x1350.png` | Seperti D, ditambah ilustrasi vektor peneliti formal memegang lembaran proposal (SVG inline `poster-e.html`), kartu deskripsi singkat "Tentang Telisik" (masalah & solusi), dan ikon fungsi di tiap tahap agen (buku, penggaris, kalkulator, perisai, clipboard, pena, surel, kunci) |
| F — Ilustrasi Ceria + Rantai Bukti | `contoh/F-ilustrasi-ceria-1080x1350.png` | Seperti E, tapi ilustrasi diganti artstyle flat ceria referensi (dua peneliti bertukar/memeriksa lembaran proposal bersama, kertas kuning melayang, latar biru langit, ekspresi wajah hidup) yang dipadukan ke palet Telisik; ikon dan deskripsi sama dengan E |
| G — Ilustrasi Anime 2D + Rantai Bukti | `contoh/G-ilustrasi-anime2d-1080x1350.png` | Seperti F, tapi ilustrasi digambar ulang gaya anime 2D mengikuti referensi Jagoding: peneliti utama anime memegang proposal menghadap pembaca (referensi 1), robot asisten kecil memegang clipboard di atas lembaran (referensi 2), peninjau memberi jempol; mata besar ber-highlight, helai & highlight rambut, bayangan wajah sel; kartu fitur bernomor di referensi menjadi 5 tahap LangGraph |
| H — Tiga Langkah + Ilustrasi Anime 2D | `contoh/H-tiga-langkah-anime-1080x1350.png` | Eksperimen komposisi ala poster referensi Jagoding: maskot anime 2D (vektor asli) mengintip di atas pil judul "3 LANGKAH SEBELUM KIRIM PROPOSAL", tiga kartu langkah bergaya kapsul, deretan badge status referensi, panel ilustrasi ruang belajar anime dengan laptop menampilkan layar asli Persetujuan Final, footer pil QR + tim |

Masing-masing juga tersedia dalam `-2160x2700.png`.

## Mengganti QR dan URL final

QR saat ini adalah placeholder `https://telisik.example/pratinjau` dan tidak dapat dibuka.
Sebelum dikumpulkan, ganti QR dengan tautan pratinjau yang bisa diakses tanpa login dan
aktif minimal sampai 19 Januari 2027.

1. Buat tautan `/share/{token}` atau halaman landing, lalu buat QR baru, misalnya dengan `segno`:
   `uv run --no-project --with segno python -c "import segno; segno.make('https://URL-FINAL').save('poster/src/qr-final.svg', scale=10, border=4, dark='#002045', light='#FFFFFF')"`
   (simpan sebagai `poster/src/qr-contoh.svg` atau ubah `src` di kedelapan HTML).
2. Ganti juga teks `telisik.example/pratinjau` dan catatan "Tautan contoh" di footer ketujuh HTML.
3. Render ulang, lalu uji pindai PNG hasilnya.

## Render ulang

Butuh Node.js 20+ dan Google Chrome di `C:/Program Files/Google/Chrome/Application/chrome.exe`.

```bash
node poster/src/render.mjs                 # semua poster, 1x dan 2x
node poster/src/render.mjs A-lembar-preflight
```

Skrip menjalankan server statis lokal dan Chrome headless lewat CDP, menunggu font serta gambar
selesai dimuat, lalu menyimpan PNG ke `contoh/`.

Berkas pendukung:

- `src/poster.css` — token warna dan tata letak semua poster (mengikuti `DESIGN.md`).
- `src/fonts/` — PT Serif, PT Sans, Spline Sans Mono beserta lisensi OFL.
- `src/shoot.mjs` — mengambil `screenshots/*.png` dari aplikasi live (`localhost:3000`, `localhost:8000`).
- `screenshots/crops/` — potongan yang dipakai poster (`crop-a-wide.png`, `crop-c-diff.png`, `crop-c-one.png`).
- `src/ilustrasi/` — ilustrasi vektor asli gaya anime 2D untuk poster H (`karakter-chibi.svg`, `latar-ruang.svg`).

## Tangkapan layar mentah antarmuka

`mentahan/` berisi tangkapan layar halaman penuh tanpa potongan dan tanpa tempelan poster,
diambil dari aplikasi live pada 2x (desktop lebar 2880 px, seluler lebar 780 px):

| Berkas | Layar |
|---|---|
| `01-masuk.png` | Halaman masuk |
| `02-beranda.png` | Beranda Proposal Saya |
| `03-buat-proyek.png` | Form Buat Proyek + panel Yang Akan Diperiksa |
| `04-ruang-kerja.png` | Ruang Kerja proyek demo (3 penggugur, 5 catatan) |
| `05-persetujuan.png` | Persetujuan Final dengan 8 temuan dan diff v1→v2 |
| `06-riwayat.png` | Riwayat versi & pemantauan proyek demo |
| `07-bandingkan.png` | Perbandingan versi v2 → v3 |
| `08-ruang-kerja-lima-temuan.png` | Ruang Kerja proyek demo lain (5 temuan) |
| `09-riwayat-terkirim.png` | Riwayat proyek terkirim (v1–v3, progres skor) |
| `10-ruang-kerja-seluler.png` | Ruang Kerja di layar seluler 390 px |
| `11-pratinjau-publik.png` | Halaman pratinjau baca-saja `/share/{token}` |
| `00-kontak-semua-layar.png` | Lembar kontak semua layar di atas |

Ambil ulang dengan `node poster/src/shoot-mentahan.mjs <token> <share-token>`.

## Catatan

- QR contoh memakai domain `telisik.example` (bukan domain nyata).
- Poster memuat penafian: hasil Telisik adalah alat bantu pemeriksaan awal, bukan keputusan resmi.
- Kalau screenshot diambil ulang, pastikan data yang tampil tetap data demo sintetis dan tidak
  memuat nama atau isi proposal orang lain.
