# LISENSI_DEPENDENSI.md — Telisik

Inventaris lisensi dependensi langsung. Diperbarui 12 Des 2026 untuk subfase 2.6.
Semua lisensi dicek dari medan `license` paket pada `node_modules` setelah
`npm ci`; tidak ada lisensi yang ditebak.

## Frontend

| Paket | Versi | Lisensi | Dipakai untuk |
|---|---|---|---|
| `next` | 16.5.1 | MIT | Kerangka aplikasi, rute, dan font |
| `react` | 19.3.1 | MIT | Antarmuka |
| `react-dom` | 19.3.1 | MIT | Render antarmuka |
| `tailwindcss` | 3.4.19 | MIT | Token dan utilitas desain |
| `autoprefixer` | 10.7.1 | MIT | Prefiks CSS lintas peramban |
| `postcss` | 8.5.35 | MIT | Pengolahan CSS |
| `typescript` | 5.9.3 | Apache-2.0 | Pemeriksaan tipe |
| `eslint` | 9.39.5 | MIT | Pemeriksaan gaya kode |
| `eslint-config-next` | 16.5.1 | MIT | Aturan ESLint Next.js |
| `tsx` | 4.23.15 | MIT | Menjalankan uji TypeScript tanpa build |
| `@types/node` | 20.x | MIT | Tipe Node.js |
| `@types/react` | 19.3.3 | MIT | Tipe React |
| `@types/react-dom` | 19.3.0 | MIT | Tipe React DOM |

## Catatan keputusan versi

- Tailwind CSS dipilih pada jalur v3 karena Tailwind v4 memuat modul ESM lewat
  `require()` yang baru didukung Node 20.19+, sedangkan mesin pengembangan
  memakai Node 20.14.
- Uji memakai `node:test` bawaan Node dengan `tsx`, bukan Vitest 5, karena
  Vitest 5 menuntut Node 22 dan versi sebelumnya membawa temuan audit
  `tinypool`. Dengan jalur ini `npm audit` bersih.
- Lisensi AGPL (misalnya PyMuPDF) tetap dilarang sesuai `AGENTS.md` §5.

## Backend

Belum ada dependensi backend pada subfase ini. Tabel backend diisi saat
`backend/` dibuat pada Fase 2.
