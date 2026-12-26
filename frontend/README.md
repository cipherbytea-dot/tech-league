# Telisik — Frontend

Aplikasi Next.js untuk Telisik: lima layar utama (Beranda, Buat Proyek, Ruang Kerja, Persetujuan Final, Riwayat) ditambah layar autentikasi, pelacakan pemeriksaan, perbandingan versi, dan pratinjau baca-saja tanpa login.

## Menjalankan

```bash
cp .env.example .env
npm ci
npm run dev
```

Buka `http://localhost:3000`. Backend FastAPI dijalankan terpisah di port `8000` (lihat `README.md` root dan `Makefile`).

| Variabel | Fungsi |
|---|---|
| `NEXT_PUBLIC_API_URL` | Alamat backend tanpa garis miring penutup, misalnya `http://localhost:8000` |
| `NEXT_PUBLIC_TRACKING_DEMO` | `1` memakai data demo sintetis di layar aplikasi; login tetap wajib. `0` memakai API sungguhan |
| `NEXT_PUBLIC_DEMO_ACCOUNTS` | Opsional; JSON akun demo untuk tombol "Set Akun" di form masuk |

Variabel yang dibaca peramban wajib berawalan `NEXT_PUBLIC_`. Jangan menaruh kunci API, kata sandi, atau token asli di berkas yang ikut di-commit.

## Rute

| Rute | Isi |
|---|---|
| `/login`, `/daftar`, `/lupa-sandi`, `/reset-sandi` | Autentikasi, pemulihan kata sandi, dan hapus akun |
| `/`, `/ruang-kerja`, `/persetujuan`, `/riwayat` | Beranda dan pintasan layar utama untuk sesi masuk |
| `/projects/new` | Form buat proyek: jenis proposal, persetujuan pemrosesan data eksplisit, unggah panduan dan draf |
| `/projects/[projectId]/ruang-kerja` | Rencana kerja agen, temuan, daftar pustaka, dan penandaan revisi |
| `/projects/[projectId]/persetujuan` | Persetujuan Final per temuan dan otorisasi pengiriman paket |
| `/projects/[projectId]/pemeriksaan` | Pelacakan run langsung (SSE) dan kendali pembatalan |
| `/projects/[projectId]/riwayat` dan `.../bandingkan` | Riwayat audit, perbandingan versi, pemantauan, dan tautan baca-saja |
| `/share/[token]` | Pratinjau baca-saja tanpa login |

Middleware melindungi rute aplikasi; `/share/[token]` dan layar auth tetap dapat dibuka tanpa sesi. Tipe permintaan dan respons mengikuti `docs/KONTRAK_API.md`; perubahan kontrak harus disepakati dengan backend pada hari yang sama.

## Periksa

```bash
npm run lint
npm run typecheck
npm test
npm run build
```

`npm test` menjalankan uji deterministik `node:test` + `tsx` lewat `scripts/run-tests.mjs`, termasuk uji komponen SSR dengan `react-dom/server`. Tidak ada panggilan jaringan atau model AI di dalam uji.

## Keamanan dan aksesibilitas

- Header keamanan disusun di `src/lib/security/headers.ts` dan dipasang untuk semua path lewat `next.config.ts`: CSP dengan origin API dan QR, `frame-ancestors 'none'`, `object-src 'none'`, `frame-src 'none'`, HSTS di produksi, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, COOP/CORP, `X-DNS-Prefetch-Control`, dan `X-Permitted-Cross-Domain-Policies`, tanpa `X-Powered-By`.
- Token sesi masih disimpan di penyimpanan peramban (belum cookie HttpOnly); migrasi ke cookie HttpOnly dicatat sebagai kebutuhan backend dan tidak diklaim sudah selesai di frontend.
- Dialog memakai `useDialogFocus` untuk fokus awal, jebakan Tab, Escape, dan pengembalian fokus ke pemicu. Tab Ruang Kerja memakai peran ARIA tab/panel dengan roving `tabIndex` dan navigasi papan tik; wadah tabel yang menggulir dapat difokus dan berlabel.
- Target sentuh minimal 24px, bahasa dokumen `id`, dan tata letak 390px diperiksa tanpa overflow horizontal. Teks antarmuka memakai bahasa indikasi, bukan vonis.

## Peta berkas

| Jalur | Isi |
|---|---|
| `src/app/` | Rute Next.js dan metadata halaman |
| `src/components/auth/` | Form masuk/daftar, pemulihan sandi, hapus akun, konfirmasi keluar |
| `src/components/new-project/` | Form buat proyek, unggah berkas, persetujuan pemrosesan data |
| `src/components/workspace/` | Tab Ruang Kerja, temuan, daftar pustaka, tabel perbandingan, dialog revisi |
| `src/components/approvals/` | Kartu perbandingan temuan, dialog keputusan, Persetujuan Final, kirim ulang paket |
| `src/components/tracking/` | Pelacakan langsung, jejak alat, kendali pembatalan |
| `src/components/history/` | Riwayat, perbandingan versi, pemantauan, hapus proyek |
| `src/components/share/` | Pratinjau baca-saja dan pengelola tautan |
| `src/components/layout/` | Kerangka aplikasi, sidebar seluler, navigasi, dialog privasi |
| `src/lib/api/` | Klien HTTP dan tipe dari kontrak |
| `src/lib/{auth,approvals,workspace,tracking,history,home,new-project,share}/` | Logika domain, reducer, hook, dan data demo |
| `src/lib/security/` | Penyusun header keamanan dan CSP |
| `scripts/run-tests.mjs` | Penjalan uji `node:test` dengan `tsx` |

Acuan keputusan aktif ada di `Revisi_PLAN.md`; acuan visual ada di `DESIGN.md` dan `referensi-ui/`.
