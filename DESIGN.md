---
version: "1.0.0"
name: "Telisik — Meja Audit Akademik"
description: "Sistem desain bergaya editorial & preflight precision untuk Telisik, aplikasi web pemeriksaan kepatuhan proposal dan verifikasi referensi berbasis agen AI, mencakup 32 layar hasil ekspor Stitch (desktop + seluler 390px) yang dipratinjau sebagai render di folder referensi-ui/."
---

# Telisik — Meja Audit Akademik

> Struktur file ini mengikuti spesifikasi kanonik **DESIGN.md** (front matter YAML + urutan 10 seksi resmi; nama seksi dipertahankan dalam istilah aslinya karena merupakan bagian dari standar). Sumber struktur: `google-labs-code/design.md` — lihat daftar referensi di bagian akhir. Seluruh nilai token disalin persis dari design system yang Anda siapkan (`telisik_design_system.md`) dan diverifikasi terhadap 32 layar hasil ekspor Stitch. Setiap layar dipratinjau sebagai hasil render di `@referensi-ui/` (desktop 1440px, seluler 390px).

## Overview

Telisik adalah **instrumen audit akademik**. Ruang Kerja berbentuk percakapan dengan agen yang bekerja memakai alat, bukan chatbot generik. Antarmukanya mengusung arah desain **Editorial & Preflight Precision** — terinspirasi inspektor pra-cetak (preflight), penampil diff dokumen hukum/kode, dan jurnal ilmiah. Setiap permukaan terasa tenang, arsip, dan terverifikasi agar peneliti Indonesia yang masih pemula (dosen muda dan mahasiswa pascasarjana) dapat memeriksa temuan kepatuhan, menelusuri verifikasi referensi lintas sumber (`Crossref → OpenAlex → DOAJ`), dan mengikuti Peninjauan Hasil otomatis tanpa distraksi.

Desain ini menolak trope generik "AI SaaS": tanpa gradien ungu-ke-biru, tanpa pendaran neon, tanpa ikon sparkle/bot, tanpa glassmorphism, dan tanpa grid kartu dekoratif. Hierarki dibangun dari kontras tipografi yang tajam, ruang kosong arsip yang lega, dan garis hairline 1px.

**Produk & pengguna.** Telisik memeriksa kepatuhan proposal (format, angka & sitasi, daftar pustaka 15 rujukan) untuk peneliti pemula yang menyiapkan proposal penelitian pemula. Akses hanya untuk pemilik proyek bersesi; tidak ada peran peninjau, tamu, atau tautan baca-saja. Ruang Kerja menampilkan percakapan agen di kolom utama dan panel artefak sekunder, dengan tombol eksplisit **Mulai Pemeriksaan** dan Peninjauan Hasil otomatis atas nama pemilik (lihat `Revisi_PLAN.md` §31). Data pengguna disimpan otomatis selama 7 hari. Data tidak melatih model AI hanya bila backend berjalan dengan `LLM_DATA_POLICY=no_training` (penyedia berbayar); jalur gratis `synthetic_only` hanya untuk data sintetis (`PLAN.md` §4.1, `docs/KONTRAK_API.md` §11).

**Arah visual.** "Meja audit arsip": latar kertas dingin `#F9F9FF`, tinta navy Prusia `#002045`, tipografi jurnal (PT Serif untuk judul editorial), dan angka bukti dalam monospace tabular. Status verifikasi selalu berpasangan container–on-container agar pemindaian risiko terbaca instan. Seluruh 32 layar dirender apa adanya dari berkas ekspor Stitch dan dibekukan sebagai gambar di `@referensi-ui/` dengan penomoran urut alur (`01-…` s.d. `32-…`).

**Acuan visual resmi implementasi.** Folder `referensi-ui/` di root repositori adalah satu-satunya acuan visual yang diikuti agent frontend saat membangun lima layar Next.js. Isinya 32 render resmi (25 desktop pada lebar 1440px dan 7 seluler pada lebar 390px) yang dibuat langsung dari berkas ekspor Stitch; nama berkas `NN-<slug>.png` mengikuti urutan alur. Token di dokumen ini adalah sumber nilai (warna, tipografi, spasi, radius, motion); gambar di `referensi-ui/` adalah sumber komposisi. Pemeriksaan kecocokan visual dilakukan terhadap gambar tersebut, bukan terhadap selera atau memori.

## Colors

Palet berporos pada **Navy Prusia akademik** yang otoritatif (`primary`) dipadukan permukaan kertas arsip yang dingin (`surface`, `surface-container-low`, `surface-container-lowest`). Warna status semantik (`success`, `warning`, `error`) secara ketat hanya untuk tiga keadaan verifikasi dan triase (**Terverifikasi**, **Perlu Ditinjau / Catatan**, **Bermasalah / Penggugur**) dan tidak pernah dipakai secara dekoratif.

- **Primary:** Navy Prusia yang dalam untuk aksi utama, indikator navigasi aktif, dan jangkar otoritatif.
- **Secondary:** Slate arsip untuk metadata pendukung, tombol sekunder, dan label struktural.
- **Status (Terverifikasi / Perlu Ditinjau / Bermasalah):** Hijau, amber, dan merah dipasangkan dengan tint container berkontras tinggi agar risiko terbaca sekali lirik.

```yaml
colors:
  light:
    primary: "#002045"
    on-primary: "#FFFFFF"
    primary-container: "#1A365D"
    on-primary-container: "#D6E3FF"
    secondary: "#555F70"
    on-secondary: "#FFFFFF"
    secondary-container: "#D9E3F8"
    on-secondary-container: "#273141"
    tertiary: "#633F0F"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FFEEDF"
    on-tertiary-container: "#482900"
    success: "#166534"
    on-success: "#FFFFFF"
    success-container: "#DCFCE7"
    on-success-container: "#14532D"
    warning: "#92400E"
    on-warning: "#FFFFFF"
    warning-container: "#FEF3C7"
    on-warning-container: "#78350F"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#F9F9FF"
    on-background: "#161C28"
    surface: "#F9F9FF"
    surface-dim: "#D4DAEB"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F1F3FF"
    surface-container: "#E8EEFF"
    surface-container-high: "#E2E8F9"
    surface-container-highest: "#DDE2F3"
    on-surface: "#161C28"
    surface-variant: "#E0E2EC"
    on-surface-variant: "#43474E"
    outline: "#74777F"
    outline-variant: "#C4C6CF"
    inverse-surface: "#2A303D"
    inverse-on-surface: "#ECF0FF"
    inverse-primary: "#ADC7F7"
  dark:
    primary: "#ADC7F7"
    on-primary: "#133057"
    primary-container: "#1A365D"
    on-primary-container: "#D6E3FF"
    secondary: "#BDC7DB"
    on-secondary: "#273141"
    secondary-container: "#40495A"
    on-secondary-container: "#D9E3F8"
    tertiary: "#F2BC82"
    on-tertiary: "#482900"
    tertiary-container: "#4F2E00"
    on-tertiary-container: "#FFDDBA"
    success: "#86EFAC"
    on-success: "#052E16"
    success-container: "#14532D"
    on-success-container: "#DCFCE7"
    warning: "#FCD34D"
    on-warning: "#451A03"
    warning-container: "#78350F"
    on-warning-container: "#FEF3C7"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#0D131F"
    on-background: "#DDE2F3"
    surface: "#0D131F"
    surface-dim: "#0D131F"
    surface-bright: "#333946"
    surface-container-lowest: "#080E1A"
    surface-container-low: "#161C28"
    surface-container: "#1A202C"
    surface-container-high: "#242A37"
    surface-container-highest: "#2F3542"
    on-surface: "#DDE2F3"
    surface-variant: "#43474E"
    on-surface-variant: "#C4C6CF"
    outline: "#8E9099"
    outline-variant: "#43474E"
    inverse-surface: "#DDE2F3"
    inverse-on-surface: "#2A303D"
    inverse-primary: "#455F88"
```

**Aturan penerapan pada layar.** Latar halaman selalu `background`/`surface` (`#F9F9FF`); kartu, tabel, dan drawer duduk di `surface-container-lowest` atau `surface-container-low` dengan hairline `outline-variant`. Semua 32 layar yang disertakan memakai mode terang; token `dark` disediakan sebagai definisi kanonik untuk implementasi mendatang, bukan variasi layar yang sudah dirancang.

## Typography

Hierarki tipografi tiga peran memisahkan otoritas editorial, kontrol antarmuka, dan bukti teknis yang terverifikasi:

- **Headline (`PT Serif`):** Serif transisional untuk judul halaman, nama proyek, dan header seksi — memberi bobot ilmiah dan membedakan heading editorial dari kontrol UI.
- **Body (`PT Sans`):** Sans-serif humanis yang bersih untuk navigasi, label formulir, badge status, dan deskripsi temuan.
- **Mono (`Spline Sans Mono`):** Monospace tabular untuk rujukan halaman (`hal. 14`), ukuran spasi/margin (`2.54 cm`), DOI, jejak fallback API, hitung mundur tenggat, dan stempel waktu audit.

```yaml
typography:
  display-lg:
    fontFamily: "PT Serif"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "PT Serif"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "PT Serif"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "PT Serif"
    fontSize: 22px
    fontWeight: 700
    lineHeight: 28px
    letterSpacing: 0px
  title-lg:
    fontFamily: "PT Sans"
    fontSize: 18px
    fontWeight: 700
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "PT Sans"
    fontSize: 16px
    fontWeight: 700
    lineHeight: 22px
    letterSpacing: 0px
  body-lg:
    fontFamily: "PT Sans"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "PT Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 21px
    letterSpacing: 0px
  body-sm:
    fontFamily: "PT Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "PT Sans"
    fontSize: 14px
    fontWeight: 700
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "PT Sans"
    fontSize: 12px
    fontWeight: 700
    lineHeight: 16px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "PT Sans"
    fontSize: 11px
    fontWeight: 700
    lineHeight: 14px
    letterSpacing: 0.3px
  mono-md:
    fontFamily: "Spline Sans Mono"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "Spline Sans Mono"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

Font dimuat via Google Fonts (`PT Sans:wght@400;700`, `PT Serif:wght@400;700`, `Spline Sans Mono:wght@400;500;600`) dan ikon memakai **Material Symbols Outlined** (kecuali ikon sparkle/bot yang dilarang). Seluruh render di `@referensi-ui/` memakai pemuatan yang sama sehingga skala teks di gambar selalu cocok dengan tabel di atas.

## Layout & Spacing

Telisik memakai **grid desktop-first dengan lebar konten maksimum tetap** (`1280px`, di dalam rail navigasi kiri persisten atau top bar bersih) dan runtuh mulus menjadi **grid satu kolom yang fluid** di tablet dan seluler (`390px`). Seluruh spasi mematuhi ritme dasar `4px`/`8px`.

- **Padding internal komponen** (`gutter-sm`, `gutter-md`) dijaga terpisah dari **spasi antar-seksi di tingkat halaman** (`gutter-xl`, `section`) supaya tabel audit dan kartu yang padat data tidak terasa sesak maupun melayang.
- **Tampilan padat data** (tabel proyek Beranda, temuan Ruang Kerja) memprioritaskan baris yang mudah dipindai dengan ruang napas vertikal yang lega dan perataan kolom yang tegas.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 24px
```

Pola grid yang terverifikasi pada layar: kartu autentikasi dua panel 12-kolom (`lg:grid-cols-12`, panel kanan navy dengan `clip-path` diagonal); beranda dan ruang kerja memakai **rail navigasi vertikal kiri** dengan lebar konten maksimum 1280px; gerbang persetujuan memakai dua kolom (perbandingan berkas di kiri, ringkasan di kanan) yang runtuh ke satu kolom pada 390px.

**Rail navigasi vertikal.** Navigasi utama duduk di kiri sebagai rail arsip setinggi layar, bukan top bar. Dua keadaan: terbuka `272px` (logo, label, badge angka) dan susut `72px` (ikon saja, label menjadi nama aksesibel dan tooltip). Tombol chevron di tepi kanan rail mengganti keadaan; pilihan disimpan di `localStorage` (`telisik.sidebar.collapsed`) dan transisi memakai `200ms` `cubic-bezier(0.2, 0, 0, 1)`. Butir aktif memakai tint `surface-container`, teks `primary`, dan garis penanda `2px` di tepi kiri. Di bawah `1024px`, rail menjadi drawer off-canvas `280px` dengan scrim polos tanpa blur; tombol menu ada di header tipis, `Escape`, scrim, dan pemilihan tautan menutupnya. Identitas pengusul dan tombol keluar tinggal di kaki rail.

## Elevation & Depth

Telisik mengandalkan **outline berkontras rendah & lapisan tonal**, bukan drop shadow.

- **Permukaan utama:** `surface` (`#F9F9FF`) berperan sebagai meja arsip.
- **Permukaan kerja terangkat:** Kartu, tabel, dan drawer duduk di `surface-container-lowest` (`#FFFFFF`) atau `surface-container-low` (`#F1F3FF`) yang dibingkai border `1px` `outline-variant` yang tegas.
- **Tanpa drop shadow berat, tanpa backdrop blur:** Overlay modal memakai backdrop `scrim` polos tanpa glassmorphism.

## Shapes

Bahasa bentuknya **tertahan dan arsitektural** — sudut sedikit membulat (`4px` hingga `8px`) yang berkomunikasi sebagai alat presisi, bukan kartu konsumen yang playful. Pengecualian arsitektural yang disengaja: tombol aksi utama pada kartu autentikasi memakai `rounded-full` (pill) sebagai aksen editorial, dan penanda status ringkas memakai `rounded-full` agar terbaca sebagai chip.

```yaml
rounded:
  sm: 4px
  DEFAULT: 6px
  md: 8px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Gerakannya tegas, mekanis, dan understated. Perubahan status interaktif (hover, fokus, pemilihan baris) selesai dalam `100ms`, sementara drawer atau panel masuk mulus dalam `200ms`. Tidak ada yang berputar terus, berdenyut, atau beranimasi dekoratif.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

Implementasi wajib menghormati `prefers-reduced-motion: reduce` (transisi dinonaktifkan, tidak ada animasi bergulir). Animasi hanya memakai `transform`/`opacity`; status tidak pernah berdenyut (pulsing) karena titik status harus terbaca sebagai bukti statis, bukan indikator "AI aktif".

## Voice & Content Strategy

- **Nada:** Objektif, transparan, dan tidak menuduh. Telisik adalah partner audit, bukan hakim.
- **Bahasa:** Bahasa Indonesia baku, sentence case untuk judul dan label.
- **Klaim indikatif:** Jangan pernah menyebut referensi yang belum terverifikasi sebagai "palsu" atau "plagiat" — selalu gunakan **"Perlu Ditinjau"** atau **"Ditarik oleh penerbit"**. Selalu bedakan **Pasti (DOCX)** vs **Perkiraan (PDF)** untuk hasil pengukuran.
- **Label aksi:** Frasa verba spesifik yang menamai hasilnya (*Buat Proyek Baru*, *Tinjau Temuan*, *Otorisasi Pengiriman*), bukan *OK* atau *Kirim* yang generik.
- **Angka & tanggal:** Format tanggal Indonesia (`11 Des 2026`, `23.59 WIB`) dan `tabular-nums` untuk skor kesiapan (`3 penggugur · 5 catatan`) serta hitung mundur (`25 hari tersisa`).

Contoh konsisten dari layar yang disertakan: status pustaka memakai "Ditarik penerbit", "Perlu Ditinjau", "Terverifikasi"; batas waktu memakai "Batas waktu: 14 hari lagi" (mono, tabular); salinan kepatuhan memakai "Hitung pasti" (DOCX) vs "Perkiraan" (PDF); dan dialog keluar selalu menjelaskan konsekuensi ("Draf dan riwayat pemeriksaan tetap disimpan 7 hari") sebelum meminta konfirmasi.

## Components

Implementasi kanonik komponen hidup di dalam markup ekspor Stitch — setiap layar memuat instance berpenanda `data-component-id="..."` / `data-component-type="..."` / `data-component-variant="..."`. Tabel berikut memetakan komponen ke layar referensinya; buka gambar render pada `@referensi-ui/` untuk melihat komponen pada konteks aslinya.

| Komponen | Varian | Layar referensi utama |
| --- | --- | --- |
| Badge | `badge-numeric`, `badge-success`, `badge-warning`, `badge-error`, `badge-status`, `badge-dot` | `@referensi-ui/07-beranda_daftar_proyek_tenggat.png`, `@referensi-ui/14-ruang_kerja_daftar_pustaka_15.png` |
| Button | `button-primary`, `button-secondary`, `button-primary-disabled`, `button-icon`, `button-with-icon` | `@referensi-ui/01-masuk_login_telisik.png`, `@referensi-ui/18-persetujuan_perbandingan_pengesahan.png` |
| Card | `card-elevated`, `card-action`, `card-interactive` | `@referensi-ui/07-beranda_daftar_proyek_tenggat.png`, `@referensi-ui/22-riwayat_versi_pemantauan_jejak_audit.png` |
| Checkbox | `checkbox-standard`, `checkbox-group` | `@referensi-ui/12-buat_proyek_unggah_persetujuan_data.png`, `@referensi-ui/18-persetujuan_perbandingan_pengesahan.png` |
| Input Field | `input-field-text`, `input-field-icon` | `@referensi-ui/01-masuk_login_telisik.png`, `@referensi-ui/03-lupa_kata_sandi_pemulihan_akun.png` |
| Modal | `modal-standard`, `modal-alert`, `modal-drawer` | `@referensi-ui/21-persetujuan_otorisasi_peninjau.png`, `@referensi-ui/05-konfirmasi_keluar_dialog_verifikasi.png`, `@referensi-ui/16-ruang_kerja_tandai_untuk_revisi.png` |
| Select | `select-native`, `select-custom` | `@referensi-ui/02-daftar_buat_akun_telisik.png` |
| Table | `table-standard`, `table-interactive` | `@referensi-ui/17-ruang_kerja_sumber_pustaka_tidak_terjangkau.png`, `@referensi-ui/07-beranda_daftar_proyek_tenggat.png` |

Spesifikasi properti varian yang diverifikasi langsung dari markup layar (semua nilai berupa referensi token di atas):

```yaml
components:
  button-primary:
    backgroundColor: "{colors.light.primary}"
    textColor: "{colors.light.on-primary}"
    typography: "{typography.label-lg}"
    rounded: "{rounded.full}"
    padding: "8px 24px"
    hover:
      backgroundColor: "{colors.light.primary-container}"
  button-secondary:
    backgroundColor: "transparent"
    textColor: "{colors.light.on-surface}"
    typography: "{typography.label-lg}"
    rounded: "{rounded.full}"
    padding: "8px 24px"
    border: "1px solid {colors.light.outline}"
  badge-success:
    backgroundColor: "{colors.light.success-container}"
    textColor: "{colors.light.on-success-container}"
    border: "1px solid {colors.light.success}"
    typography: "{typography.label-md}"
    rounded: "{rounded.sm}"
  badge-warning:
    backgroundColor: "{colors.light.warning-container}"
    textColor: "{colors.light.on-warning-container}"
    border: "1px solid {colors.light.warning}"
    typography: "{typography.label-md}"
    rounded: "{rounded.sm}"
  badge-error:
    backgroundColor: "{colors.light.error-container}"
    textColor: "{colors.light.on-error-container}"
    border: "1px solid {colors.light.error}"
    typography: "{typography.label-md}"
    rounded: "{rounded.sm}"
  badge-numeric:
    backgroundColor: "{colors.light.secondary-container}"
    textColor: "{colors.light.on-secondary-container}"
    border: "1px solid {colors.light.outline-variant}"
    typography: "{typography.label-md}"
    rounded: "{rounded.sm}"
    features: "tabular-nums"
  card-elevated:
    backgroundColor: "{colors.light.surface-container-lowest}"
    border: "1px solid {colors.light.outline-variant}"
    rounded: "{rounded.md}"
    padding: "{spacing.gutter-lg}"
  input-field-icon:
    textColor: "{colors.light.on-surface}"
    typography: "{typography.body-md}"
    border: "0 0 1px 0 solid {colors.light.outline-variant}"
    focus:
      borderBottomColor: "{colors.light.primary}"
```

## Do's and Don'ts

- **Do** gunakan border hairline `1px` `outline-variant` dan tangga permukaan tonal (`surface` → `surface-container-lowest`) untuk membangun hierarki.
- **Do** gunakan `Spline Sans Mono` dengan `tabular-nums` untuk hitungan kesiapan, rujukan halaman, DOI, dan hitung mundur tenggat.
- **Do** tampilkan pemberitahuan batas klaim (claim-boundary) secara jelas pada ringkasan audit tanpa menyembunyikannya.
- **Don't** gunakan gradien ungu/biru, aksen neon, `backdrop-blur` glassmorphism, atau garis dekoratif `border-l-4` pada kartu.
- **Don't** gunakan ikon sparkle AI, titik status berdenyut, atau gelembung obrolan chatbot.
- **Don't** gunakan kelas Tailwind generik untuk warna atau ukuran font (`bg-blue-500`, `text-2xl`).

## Screen Inventory & Flows

> Seksi pelengkap (di luar 10 seksi kanonik) untuk inventaris 32 layar hasil ekspor Stitch. Setiap layar dapat dibuka sebagai gambar render pada `@referensi-ui/` dengan pola nama `NN-<nama-layar>.png`; penomoran mengikuti urutan alur. Layar dengan kata **dialog/modal** adalah snapshot keadaan terbuka (scrim polos tanpa blur).

### 1. Autentikasi & Akses (6 layar)

| Layar | Render | Catatan |
| --- | --- | --- |
| Masuk (Login) | `@referensi-ui/01-masuk_login_telisik.png` | Kartu split diagonal; navigasi ke daftar, lupa sandi, dan beranda |
| Daftar (Buat Akun) | `@referensi-ui/02-daftar_buat_akun_telisik.png` | Form registrasi + `select-native` peran/institusi |
| Lupa Kata Sandi & Pemulihan | `@referensi-ui/03-lupa_kata_sandi_pemulihan_akun.png` | Panel pemulihan dengan status "tautan terkirim" |
| Dialog Kebijakan Privasi (Simpan 7 Hari) | `@referensi-ui/04-dialog_kebijakan_privasi_simpan_7_hari.png` | `modal-standard` kebijakan retensi 7 hari |
| Dialog Konfirmasi Keluar | `@referensi-ui/05-konfirmasi_keluar_dialog_verifikasi.png` | `modal-alert` di atas beranda dengan temuan terbuka |
| Pratinjau Baca-Saja (Tautan & QR Poster) | `@referensi-ui/06-pratinjau_baca_saja_tautan_qr_code_poster_tanpa_login.png` | Gerbang tamu tanpa login + QR |

### 2. Beranda Pengusul (5 layar)

| Layar | Render | Catatan |
| --- | --- | --- |
| Daftar Proyek & Tenggat | `@referensi-ui/07-beranda_daftar_proyek_tenggat.png` | Tabel `table-interactive` + filter status + tenggat mono |
| Kondisi Kosong — Belum Ada Proyek | `@referensi-ui/08-beranda_kondisi_kosong_belum_ada_proyek.png` | Empty state + satu CTA |
| Status Proyek: Perlu Perbaikan | `@referensi-ui/09-beranda_perlu_perbaikan.png` | Variasi status temuan penggugur |
| Status Proyek: Menunggu Peninjau | `@referensi-ui/10-beranda_menunggu_peninjau.png` | Variasi status antre peninjau |
| Status Proyek: Terkirim | `@referensi-ui/11-beranda_terkirim.png` | Variasi status terkirim/final |

### 3. Buat Proyek & Pemeriksaan Agen (2 layar)

| Layar | Render | Catatan |
| --- | --- | --- |
| Buat Proyek — Unggah & Persetujuan Data | `@referensi-ui/12-buat_proyek_unggah_persetujuan_data.png` | Wizard 4 langkah: info, unggah, cakupan, persetujuan data |
| Proses Pemeriksaan Agen — Pelacakan Langsung | `@referensi-ui/13-proses_pemeriksaan_agen_pelacakan_langsung.png` | Timeline agen + jejak pelacakan langsung |

### 4. Ruang Kerja Audit (4 layar)

| Layar | Render | Catatan |
| --- | --- | --- |
| Daftar Pustaka (15 Rujukan) | `@referensi-ui/14-ruang_kerja_daftar_pustaka_15.png` | Tab Temuan (8) / Daftar Pustaka (15); rantai Crossref → OpenAlex → DOAJ |
| Audit Rantai Referensi | `@referensi-ui/15-ruang_kerja_audit_rantai_referensi.png` | Bukti per temuan: halaman panduan vs draf, DOI, retraksi |
| Tandai untuk Revisi (Drawer) | `@referensi-ui/16-ruang_kerja_tandai_untuk_revisi.png` | `modal-drawer` penandaan temuan + catatan |
| Sumber Pustaka Tidak Terjangkau (Error) | `@referensi-ui/17-ruang_kerja_sumber_pustaka_tidak_terjangkau.png` | State gangguan layanan verifikasi + coba ulang |

### 5. Gerbang Persetujuan (4 layar)

| Layar | Render | Catatan |
| --- | --- | --- |
| Persetujuan — Perbandingan & Pengesahan | `@referensi-ui/18-persetujuan_perbandingan_pengesahan.png` | Diff berkas v2→v3, centang pengusul, gate peninjau |
| Dialog Unggah PDF Pengesahan & Catatan | `@referensi-ui/19-persetujuan_unggah_pdf_pengesahan_catatan.png` | `modal-standard` unggah pengesahan + catatan |
| Persetujuan Tahap 2 — Peran Peninjau | `@referensi-ui/20-persetujuan_tahap_2_peran_peninjau.png` | Tampilan peran peninjau pada gerbang yang sama |
| Otorisasi Peninjau (Modal) | `@referensi-ui/21-persetujuan_otorisasi_peninjau.png` | `modal-standard` otorisasi & buat berkas akhir v3 |

### 6. Riwayat & Jejak Audit (4 layar)

| Layar | Render | Catatan |
| --- | --- | --- |
| Riwayat Versi, Pemantauan & Jejak Audit | `@referensi-ui/22-riwayat_versi_pemantauan_jejak_audit.png` | Linimasa v1–v3, pemantauan pustaka pasca-kirim, retensi 7 hari |
| Bandingkan Versi v2 - v3 | `@referensi-ui/23-riwayat_bandingkan_versi_v2_v3.png` | Diff dua versi berkas |
| Dialog Konfirmasi Hapus Data Proyek | `@referensi-ui/24-riwayat_konfirmasi_hapus_data_proyek.png` | `modal-alert` hapus permanen |
| Lampiran Riwayat Audit (PDF) | `@referensi-ui/25-lampiran_riwayat_audit_pdf.png` | Representasi lampiran PDF ringkasan kepatuhan |

### 7. Seluler 390px (7 layar)

| Layar | Render | Catatan |
| --- | --- | --- |
| Masuk | `@referensi-ui/26-masuk_seluler_390px.png` | Varian kartu ringkas; dirender pada viewport 390px |
| Beranda | `@referensi-ui/27-beranda_seluler_390px.png` | Kartu statistik bertumpuk + hamburger |
| Buat Proyek | `@referensi-ui/28-buat_proyek_seluler_390px.png` | Wizard satu kolom |
| Ruang Kerja | `@referensi-ui/29-ruang_kerja_seluler_390px.png` | Temuan satu kolom |
| Persetujuan | `@referensi-ui/30-persetujuan_seluler_390px.png` | Gate persetujuan satu kolom |
| Riwayat | `@referensi-ui/31-riwayat_seluler_390px.png` | Linimasa versi satu kolom |
| Pratinjau Baca-Saja | `@referensi-ui/32-pratinjau_baca_saja_seluler_390px.png` | Gerbang tamu seluler |

**Peta antar-layar (sesuai tautan di dalam desain):** layar beranda dituju oleh tautan `#beranda`; alur Buat Proyek oleh `#buat-proyek`; Ruang Kerja oleh `#ruang-kerja`; Gerbang Persetujuan oleh `#gerbang-persetujuan`/`#persetujuan`; Tahap 2 Peninjau oleh `#persetujuan-tahap-peninjau`; Riwayat oleh `#riwayat`; Dialog Kebijakan Privasi oleh `#kebijakan-privasi`; Masuk oleh `#masuk`; Daftar oleh `#daftar`; Lupa Kata Sandi oleh `#lupa-sandi`; Pratinjau Baca-Saja oleh `#pratinjau`. Aksi dialog statis (`#mengerti`, `#tutup`, `#kirim-tautan`) adalah penanda penutupan dialog pada keadaan terbuka, bukan pindah layar.

## Addendum: Landing Publik Redesain 3 Viewport (28 Des 2026, diperbarui 29 Des 2026)

Landing publik di `/` memakai desain dari berkas acuan `telisik_landing_page_redesign_3_viewport.html`, menggantikan arah Swiss editorial sebelumnya. Lima layar aplikasi tetap memakai token, tipografi, dan komponen pada bagian sebelumnya; addendum ini hanya berlaku di dalam scope `.landing-redesign` dan token `landing.*`.

### Prinsip dan Tata Letak

- Palet netral putih–abu dengan aksen cobalt `#0F37B8` untuk CTA, tautan, fokus, seleksi, dan penanda bagian; permukaan putih `#FFFFFF`, `#F5F7FA`, dan `#E9EDF3` dengan garis hairline `#E2E6EC`.
- Tipografi display Plus Jakarta Sans (600/700/800) dan teks Inter (400/500/600) dimuat lewat `next/font/google` dengan variabel `--font-plus-jakarta` dan `--font-inter`; angka memakai varian tabular.
- Container maksimal `1200px` dengan gutter `20px` (seluler), `28px` (tablet `640px`), dan `32px` (desktop `1024px`).
- Header sticky setinggi `68px` di seluler dan `78px` mulai `768px`; latar berubah menjadi putih transparan dengan blur dan garis bawah setelah halaman digulir. Navigasi desktop disembunyikan di bawah `768px` dan diganti tombol menu yang membuka drawer.
- Hero memuat judul `Periksa proposal sebelum dikirim.`, deskripsi, CTA `/daftar`, dan panel **Simulasi verifikasi pustaka** bertab dengan tabel empat kolom (`Entri pustaka`, `Status`, `Sumber`, `Catatan kecocokan`) yang menyusut menjadi dua kolom di tablet dan satu kolom di seluler.
- Section `Yang diperiksa.` berisi lima baris pipeline bernomor cobalt; section `Cara kerja.` berlatar cobalt penuh dengan empat langkah bergaris batas putih transparan; section `Tidak ditemukan bukan berarti palsu.` dua kolom berisi tiga batas klaim, tautan privasi, dan CTA; footer tiga kolom.
- Fokus keyboard memakai outline `2px #0F37B8` dengan offset `2px`; seleksi teks memakai latar cobalt dengan teks putih.

### Token

| Token Tailwind | Nilai | Pemakaian |
|---|---|---|
| `landing.paper` | `#FFFFFF` | Latar utama dan kartu |
| `landing.surface` | `#F5F7FA` | Kepala workbench dan panel pendamping |
| `landing.stage` | `#E9EDF3` | Permukaan panggung |
| `landing.line` | `#E2E6EC` | Garis hairline |
| `landing.ink` | `#0D1117` | Teks utama |
| `landing.muted` | `#4B5563` | Teks pendamping |
| `landing.cobalt` / `landing.cobalt-hover` | `#0F37B8` / `#0B2A90` | CTA, tautan, fokus, seleksi |
| `landing.verified` / `landing.verified-bg` | `#0F766E` / `#ECFDF5` | Status terverifikasi |
| `landing.review` / `landing.review-bg` | `#B45309` / `#FFFBEB` | Status perlu ditinjau |
| `landing.issue` / `landing.issue-bg` | `#B91C1C` / `#FEF2F2` | Status bermasalah |

### Komponen dan Konten

- `LandingPage` merangkai `LandingHeader` (status gulir, `LandingHeaderActions`, tombol menu, `LandingMobileDrawer`), `LandingHero` + `LandingWorkbench` + `LandingWorkbenchPanel`, `LandingChecks`, `LandingWorkflow`, `LandingBoundary`, dan `LandingFooter`; `LandingLogo` dipakai bersama header dan footer.
- Logo resmi Telisik memakai aset `logo-telisik.svg` di root repositori dan dirender oleh komponen bersama `TelisikLogo` (`frontend/src/components/brand/TelisikLogo.tsx`) dengan `viewBox="0 0 512 512"` serta ID clip unik per instance. `Brand` (login, daftar, lupa/reset sandi, header/sidebar aplikasi) dan `LandingLogo` (header/footer landing) memakai komponen yang sama; ikon dokumen lama tidak lagi dipakai.
- `LandingCta` dan `LandingAccountLinks` membaca status sesi lewat hook `useHasValidSession`; tamu melihat CTA `Buat akun` dan tautan `Masuk`, sedangkan pengguna bersesi melihat CTA `Buka dasbor` ke `/beranda` di header, hero, section batas klaim, drawer seluler, dan footer.
- `LandingWorkbench` adalah komponen klien dengan tab ARIA (`role="tablist"`, `tab`, `tabpanel`) yang dapat diganti lewat klik maupun tombol panah, `Home`, dan `End`.
- Konten bertipe tinggal di `frontend/src/lib/landing/content.ts` (navigasi, pipeline, cara kerja, batas klaim) dan `frontend/src/lib/landing/workbench.ts` (tiga panel contoh entri). Seluruh entri dan skor workbench diberi label simulasi/contoh, bukan data nyata.
- Tiga status referensi memakai `StatusBadge` bersama dengan varian `landing`: `Terverifikasi` (`success`), `Perlu ditinjau` (`warning`), dan `Bermasalah` (`error`).
- Klaim hanya menyebut fitur nyata: pemeriksaan format, kepatuhan panduan, lintas-cek sitasi dua arah, pemeriksaan angka, verifikasi pustaka ke Crossref/OpenAlex/DOAJ, revisi berkas baru tanpa menimpa berkas asli, Peninjauan Hasil otomatis dengan audit `auto`, dan masa simpan 7 hari. Toolbar pratinjau 3-viewport dari berkas HTML tidak dimasukkan ke landing produksi.
- Untuk tamu, CTA utama menuju `/daftar` dan `/login?next=%2Fberanda`; untuk pengguna bersesi, CTA utama menjadi `Buka dasbor` ke `/beranda`. Dialog kebijakan privasi dibuka dari section batas klaim dan footer.

### Rute dan Sesi

- `/` selalu menampilkan landing page, baik untuk tamu maupun pengguna bersesi; `/beranda` adalah dasbor daftar proyek yang terlindungi sesi.
- Pengguna tanpa sesi yang membuka `/beranda` diarahkan ke `/login?next=%2Fberanda`; pengguna bersesi tidak dialihkan dari `/` dan mendapatkan tombol `Buka dasbor`.
- Tautan logo, navigasi, redirect setelah daftar/hapus, dan fallback `safeNextPath` mengarah ke `/beranda`, bukan `/`.

## Addendum: Brand dan Kartu Form Autentikasi (1 Jan 2027)

Perubahan ini hanya berlaku pada halaman `/login` dan `/daftar`; ukuran `Brand` bawaan di sidebar, header aplikasi, dan halaman pemulihan sandi tidak berubah.

### Brand

- `Brand` memiliki varian `size="large"` di samping ukuran bawaan `default`.
- Ukuran bawaan tetap: logo `32px` (`size-8`), teks `Telisik` `18px`, tagline `Cek Proposal` `10.85px`, jarak `8px`.
- Varian besar: logo `44px` (`size-11`), teks `Telisik` `24px`, tagline `12px` (`text-xs`), jarak `10px`. Varian ini dipakai `AuthBrandBar` sehingga konsisten di `/login` dan `/daftar`, termasuk saat tagline tampil di seluler.

### Kartu Form

- Kartu autentikasi diperlebar dari `max-w-[900px]` menjadi `max-w-[1080px]` dan memakai tinggi minimum `500px` pada breakpoint `lg` (`lg:min-h-[500px]`), tetap dua kolom di desktop dan satu kolom di bawah `lg`.
- Kolom form memakai padding `lg:px-12 lg:py-11` (`48px` kiri-kanan, `44px` atas-bawah); di bawah `lg` tetap `px-6 py-7 sm:px-8` agar tidak meluber di seluler.
- Panel hero login memakai `pl-16 pr-12 py-14`; panel hero daftar memakai `lg:px-14 lg:py-14`. Judul panel naik dari `34px` menjadi `38px` dengan `leading-[44px]`, teks pendamping `14px` dengan `leading-[22px]`.
- Judul utama `Masuk` dan `Buat Akun` naik dari `28px` menjadi `32px` dengan `leading-[38px]`; jarak form menjadi `mt-6`, `LoginCredentialsForm` memakai `space-y-6`, dan form daftar memakai `space-y-5`.

## References

1. Google Labs, *design.md — Official Specification* (`docs/spec.md`), repo `google-labs-code/design.md` — struktur kanonik 10 seksi + front matter YAML: https://github.com/google-labs-code/design.md/blob/main/docs/spec.md
2. DESIGN.md directory, *Anatomy of a DESIGN.md* (urutan kanonik & praktik token): https://designmd.app
3. Atlassian Design, *Atlassian's DESIGN.md is here* (pola pemakaian file portable): https://www.atlassian.com/blog/how-we-build/atlassians-design-md-is-here-what-we-learned-testing-portable-design-context-in-practice
4. Bahan internal: `telisik_design_system.md` (sumber nilai token) dan 6 arsip `stitch_anti_ai_web_design_direction*.zip` (sumber 32 layar; tiap layar = `<nama-layar>/code.html`). Salinan render final ke-32 layar tersedia di folder `referensi-ui/` repositori.

