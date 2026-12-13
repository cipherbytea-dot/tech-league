# fixtures/
Data uji sintetis untuk Telisik. Tidak ada proposal, penulis, lembaga, atau
jurnal nyata di dalam berkas ini.

| Berkas | Isi |
|---|---|
| `guides/panduan_hibah_pemula_2027_fiktif.pdf` | Panduan hibah fiktif berisi aturan format, anggaran, tim, dan rujukan; halaman 3 memuat tabel aturan mesin 18 baris |
| `drafts/proposal_fiktif_v1.docx` | Draf proposal fiktif dua bagian dengan pelanggaran yang disengaja |
| `drafts/format_cases/*.docx` | Sepuluh draf uji pengukuran format DOCX dengan nilai harapan di manifest |
| `drafts/format_cases/*.pdf` | Enam draf uji pengukuran format PDF dengan rentang nilai harapan di manifest |
| `api/` | Rekaman respons Crossref, OpenAlex, dan DOAJ yang dibangun tangan |
| `manifest.json` | Nilai yang diharapkan, dipakai uji dan `make seed` |

Rekaman pada `api/` bukan panggilan jaringan. Bentuknya meniru respons asli,
tetapi seluruh DOI, penulis, dan jurnal adalah rekaan. Uji tidak boleh memanggil
layanan luar.

Bangkitkan ulang dengan `make fixtures`, lalu periksa dengan `make seed`.
Hasil bangkit ulang identik karena cap waktu zip dan urutan medan tetap.
