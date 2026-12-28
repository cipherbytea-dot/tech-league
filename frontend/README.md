# Telisik — Frontend

Aplikasi Next.js untuk Telisik. Subfase 2.6 mencakup panel pelacakan agen:
strip rencana di Ruang Kerja dan layar pelacakan langsung.

## Menjalankan

```bash
npm ci
npm run dev
```

Buka `http://localhost:3000`. Rute `/` menampilkan landing publik; dasbor
daftar proyek berada di `/beranda` dan membutuhkan sesi masuk. Tanpa backend, isi `.env` dengan
`NEXT_PUBLIC_TRACKING_DEMO=1` untuk memakai data demo sintetis di
`src/lib/tracking/demo.ts`. Untuk API sungguhan, set `NEXT_PUBLIC_API_URL`
dan `NEXT_PUBLIC_TRACKING_DEMO=0`.

## Periksa

```bash
npm run lint
npm run typecheck
npm test
npm run build
```

`npm test` menjalankan uji deterministik dengan `node:test` + `tsx`
(lihat `scripts/run-tests.mjs`). Tidak ada jaringan atau model AI di dalam uji.

## Peta berkas

| Jalur | Isi |
|---|---|
| `src/app/` | Rute: landing publik `/`, dasbor `/beranda`, auth, `projects/[projectId]/ruang-kerja`, `projects/[projectId]/pemeriksaan` |
| `src/components/landing/` | Komponen landing publik redesain 3 viewport (header sticky, drawer seluler, workbench bertab) dan uji render |
| `src/components/layout/` | Kepala, navigasi, kaki, dialog privasi |
| `src/lib/landing/` | Konten landing bertipe, panel simulasi verifikasi pustaka, dan tiga status referensi |
| `src/components/tracking/` | Panel rencana, tahapan, jejak alat, kendali pembatalan |
| `src/components/workspace/` | Kerangka Ruang Kerja dan judul proyek |
| `src/lib/api/` | Tipe kontrak dan klien HTTP |
| `src/lib/tracking/` | Reducer, parser SSE, hook pelacakan, label, format, data demo |

Kontrak tipe mengikuti `docs/KONTRAK_API.md`. Perubahan kontrak harus
disepakati dengan backend pada hari yang sama.
