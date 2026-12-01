# Status Proyek AI Research Trends

Per 2 Desember 2026. Dokumen ini hanya memuat hal yang sudah dibuktikan lewat uji, pemeriksaan data asli, atau tampilan website online. Hal yang belum dibuktikan ditulis sebagai belum.

Website: https://ai-research-trends.k8-289349331.workers.dev
Repository: https://github.com/Dedifirmansyah765/ai-research-trends

## 1. Selesai

| Bagian | Bukti |
|---|---|
| Website 6 halaman (Overview, Research Trends, Categories, Topic Explorer + Topic Detail, Forecast, About), tema terang/gelap, bahasa EN/ID, tampilan ponsel, animasi perpindahan halaman, judul tab per halaman | Diperiksa di alamat online, termasuk halaman bahasa Indonesia |
| Data asli dari Firebase: 631.094 artikel AI, 396 topik (221 model pertama + 175 topik baru), 1992 sampai Oktober 2026 | Cocok di Overview, About, dan alat pembanding Firebase |
| Total dataset 3.252.452 artikel (snapshot Kaggle v312) | Hitungan baris berkas snapshot |
| Struktur `public/` di Firebase dan aturan keamanan (baca publik, tulis ditolak) | Uji Rules playground dan uji langsung (akar `Permission denied`, `public/metadata.json` terbaca) |
| Contoh artikel per topik: 3 artikel per topik untuk 396 topik (1.188 artikel, 2023 sampai Oktober 2026), tampil di Topic Detail dengan tautan ke arXiv | Dijalankan pada data asli dan terlihat di website online |
| Pipeline pembaruan bulanan: arXiv API, penetapan topik dua tahap, tambah ke SQLite atomik dengan cadangan, deret bulanan, momentum, kategori, penerbitan ke Firebase | Dijalankan pada data asli (29 November 2026): 6.090 artikel baru diproses dan diterbitkan |
| GitHub: riwayat commit, CI (uji Python dan build frontend), Issue pengingat bulanan | CI hijau di GitHub. Pengingat bulanan ditulis; belum terbukti berjalan pada jadwalnya |
| Hosting Cloudflare dengan build otomatis dari GitHub | Build berhasil dan versi online terverifikasi |
| Dokumentasi: README, README_DEPLOYMENT, FIREBASE_SCHEMA, MONTHLY_UPDATE, dokumen ini | Ada di repository |

## 2. Hasil pengujian

- 36 uji unit Python lulus di komputer pemilik proyek (33 uji sebelumnya juga lulus di GitHub CI).
- Gerbang regresi pada data asli: deret bulanan 2023-01 sampai 2026-10 dihitung ulang dari `arxiv_new.db`, selisih 0 terhadap `deret_bulanan_1992_2026.csv`.
- Statistik kategori: total artikel unik 631.094, sama dengan total artikel AI. Uji penjaga mencegah filter abstrak hilang lagi.
- Alat pembanding Firebase: 396 topik dan statistik tahunan hasil susunan lokal sama dengan yang tayang (0 selisih).
- Belum teruji: uji beban, beberapa browser, audit aksesibilitas dan Lighthouse, dan penyebab pasti scrollbar horizontal pada tampilan sempit. Setelah pengaman CSS ditambahkan, pemilik proyek melaporkan scrollbar itu tidak lagi muncul; penyebabnya tidak diselidiki.

## 3. Belum atau tidak dilakukan

- Peta topik UMAP. Pusat topik hanya tersedia untuk 221 topik model pertama, tidak untuk 175 topik baru.
- Pembaruan penuh otomatis di GitHub Actions. Tidak mungkin tanpa memindahkan database dan model ke luar komputer pemilik. Pengganti: skrip satu perintah dan Issue pengingat.
- Peramalan ulang tiap bulan. Node `forecasts` hanya diubah lewat proses penelitian yang disengaja.
- Pelatihan ulang model BERTopic. Sengaja tidak dilakukan tiap bulan.
- Domain pribadi.

## 4. Hasil penelitian yang perlu diketahui

- Backtest topik model pertama: ARIMA MAE 3,83 (RMSE 4,80), Prophet 3,93 (4,87), Naive 4,46 (5,51). Prophet lebih baik dari Naive tetapi tidak lebih baik dari ARIMA. Ramalan total 2026 sampai 2028 memakai ETS tren teredam, dan skenario atas bukan interval kepercayaan statistik.
- Momentum (perubahan pangsa 12 bulan terakhir): 23 topik naik, 53 stabil, 44 turun, 276 data belum cukup (kurang dari 200 artikel).
- Sekitar 44% artikel 2026 berstatus noise (tidak masuk topik).
- Kualitas model pertama (221 topik): NPMI rata-rata 0,365 (median 0,361, seluruh topik di atas nol) pada sampel 100.000 abstrak; diversitas topik 0,751; konsistensi penetapan 92,8%.
- Pemeriksaan manual dua penilai: label topik, 58 abstrak dari 29 topik, rata-rata 82,8% sesuai (kesepakatan 93,1%, kappa 0,759). Noise yang dipindahkan, 40 abstrak, 67,5% sesuai (kesepakatan 80,0%, kappa 0,564). Keduanya sampel, bukan akurasi seluruh topik.
- Hiperparameter model final: UMAP n_neighbors 15, n_components 5, min_dist 0,0, cosine; HDBSCAN min_cluster_size 150.
- Ke-175 topik baru belum diperiksa oleh penilai manusia.
- Penurunan stat.ML setelah 2020 kemungkinan terkait praktik cross-listing arXiv. Penyebab pastinya belum diverifikasi.

## 5. Koreksi yang perlu dibawa ke naskah

- Koherensi yang diukur adalah NPMI, bukan C_v.
- min_cluster_size model final 150, bukan 60 (60 hanya percobaan awal pada sampel).
- Jumlah artikel dataset 3.252.452 (semua bidang) dan 631.094 untuk artikel AI, bukan 2.272.690.
- Jangan memakai 88,3% dan 70% dari penilaian awal. Pakai hasil dua penilai di atas.
- Tulis bahwa 175 topik baru belum diverifikasi manual.

## 6. Operasional

- Pembaruan bulanan: `scripts\run_monthly.ps1` untuk uji coba, `scripts\run_monthly.ps1 -Publish` untuk menerbitkan. Panduan dan gerbang pemeriksaan ada di `docs/MONTHLY_UPDATE.md`.
- Variabel yang dibutuhkan: build variables Cloudflare (`NODE_VERSION` dan tujuh `VITE_FIREBASE_*`); variabel lokal `FIREBASE_SERVICE_ACCOUNT` dan `FIREBASE_DATABASE_URL`. Tidak ada GitHub Secrets yang dibutuhkan.
- Kunci service account disimpan di luar proyek. Kunci lama sudah dicabut.
- Setiap run pipeline membuat cadangan database, CSV, dan `public/` di folder `pipeline_runs`.
- `migrate_to_public.py` menimpa seluruh node `public/`. Jangan dipakai setelah pipeline bulanan berjalan, kecuali dengan semua opsi berkas yang sama.
- Contoh artikel per topik tidak ikut diperbarui otomatis; segarkan sesekali dengan `export_topic_examples.py` dan `publish_topic_examples.py`.
- `NODE_VERSION` di Cloudflare masih 20; menaikkannya ke 22 opsional.

## 7. Langkah manual tersisa

1. Perbarui angka di naskah (bagian 5).
2. Jalankan pembaruan bulanan pertama pada awal Desember 2026 (sekitar tanggal 2 sampai 3) agar data November masuk, lalu setiap awal bulan. Sebuah bulan dihitung setelah artikel bulan berikutnya muncul di database.
3. Tutup Issue pengingat setiap bulan setelah pembaruan selesai.
