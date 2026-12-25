# fixtures/
Data uji sintetis untuk Telisik. Tidak ada proposal, penulis, lembaga, atau
jurnal nyata di dalam berkas ini.

| Berkas | Isi |
|---|---|
| `guides/panduan_proposal_pemula_2027_fiktif.pdf` | Panduan proposal fiktif berisi aturan format, anggaran, tim, dan rujukan |
| `drafts/proposal_fiktif_v1.docx` | Draf proposal fiktif dua bagian dengan pelanggaran yang disengaja |
| `drafts/format_cases/*.docx` | Sepuluh draf uji pengukuran format DOCX dengan nilai harapan di manifest |
| `drafts/format_cases/*.pdf` | Enam draf uji pengukuran format PDF dengan rentang nilai harapan di manifest |
| `drafts/check_cases/citation*.docx` | Lima draf uji lintas-cek sitasi, 20 entri pustaka, APA dan IEEE |
| `drafts/check_cases/citation_pdf_smoke.pdf` | Uji asap lintas-cek sitasi pada PDF |
| `drafts/check_cases/number*.docx` | Lima draf uji konsistensi angka: anggaran, durasi, anggota, judul |
| `drafts/check_cases/number_pdf_smoke.pdf` | Uji asap konsistensi angka pada PDF |
| `drafts/penelitian/*.docx` | Tiga draf uji jenis penelitian: bersih, margin menyimpang, sitasi dua arah |
| `drafts/pengabdian/*.docx` | Tiga draf uji jenis pengabdian: bersih, anggaran melebihi, struktur dan mitra |
| `drafts/pendidikan/*.docx` | Tiga draf uji jenis pendidikan: bersih, margin menyimpang, CPMK dan modul kosong |
| `api/references/responses.json` | Rekaman tiga sumber untuk 21 referensi uji: 20 benchmark rantai fallback + 1 mismatch DOAJ |
| `api/` | Rekaman respons Crossref, OpenAlex, dan DOAJ yang dibangun tangan |
| `manifest.json` | Nilai yang diharapkan, dipakai uji dan `make seed` |

Rekaman pada `api/` bukan panggilan jaringan. Bentuknya meniru respons asli,
tetapi seluruh DOI, penulis, dan jurnal adalah rekaan. Uji tidak boleh memanggil
layanan luar.

Bangkitkan ulang dengan `make fixtures`, lalu periksa dengan `make seed`.
Hasil bangkit ulang identik karena cap waktu zip dan urutan medan tetap.
