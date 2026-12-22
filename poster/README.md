# Contoh Poster Telisik — Tech League 2026

Tiga konsep poster 4:5 (1080×1350 dan master 2160×2700) untuk Tim **Besoq Aza**.
Semua tangkapan layar berasal dari aplikasi live dengan data demo sintetis.

## Hasil

| Konsep | Berkas | Sudut pandang |
|---|---|---|
| A — Lembar Preflight | `contoh/A-lembar-preflight-1080x1350.png` | Editorial kertas arsip: judul besar, layar Persetujuan Final, lima fitur utama |
| B — Rantai Bukti | `contoh/B-rantai-bukti-1080x1350.png` | Arsitektur: graf LangGraph lima tahap, jeda Persetujuan Final, tiga status referensi |
| C — Dari 3 ke 0 | `contoh/C-dari-3-ke-0-1080x1350.png` | Sebelum–sesudah: split merah/hijau v2 → v3 dengan bukti baris diff |

Masing-masing juga tersedia dalam `-2160x2700.png`.

## Mengganti QR dan URL final

QR saat ini adalah placeholder `https://telisik.example/pratinjau` dan tidak dapat dibuka.
Sebelum dikumpulkan, ganti QR dengan tautan pratinjau yang bisa diakses tanpa login dan
aktif minimal sampai 19 Januari 2027.

1. Buat tautan `/share/{token}` atau halaman landing, lalu buat QR baru, misalnya dengan `segno`:
   `uv run --no-project --with segno python -c "import segno; segno.make('https://URL-FINAL').save('poster/src/qr-final.svg', scale=10, border=4, dark='#002045', light='#FFFFFF')"`
   (simpan sebagai `poster/src/qr-contoh.svg` atau ubah `src` di ketiga HTML).
2. Ganti juga teks `telisik.example/pratinjau` dan catatan "Tautan contoh" di footer ketiga HTML.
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

- `src/poster.css` — token warna dan tata letak ketiga poster (mengikuti `DESIGN.md`).
- `src/fonts/` — PT Serif, PT Sans, Spline Sans Mono beserta lisensi OFL.
- `src/shoot.mjs` — mengambil `screenshots/*.png` dari aplikasi live (`localhost:3000`, `localhost:8000`).
- `screenshots/crops/` — potongan yang dipakai poster (`crop-a-wide.png`, `crop-c-diff.png`, `crop-c-one.png`).

## Catatan

- QR contoh memakai domain `telisik.example` (bukan domain nyata).
- Poster memuat penafian: hasil Telisik adalah alat bantu pemeriksaan awal, bukan keputusan resmi.
- Kalau screenshot diambil ulang, pastikan data yang tampil tetap data demo sintetis dan tidak
  memuat nama atau isi proposal orang lain.
