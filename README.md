# AI Research Trends

Website: https://ai-research-trends.k8-289349331.workers.dev

Platform interaktif untuk menjelajahi perkembangan penelitian Artificial Intelligence dari metadata dan abstrak arXiv: 396 topik hasil BERTopic, pertumbuhan publikasi per tahun dan per kategori, momentum topik, serta skenario ramalan statistik 2026–2028.

Proyek penelitian Kelompok 8, Program Studi S1 Teknik Informatika, Universitas Negeri Surabaya (Dedi Firmansyah, Priyo Prakuso, Tabligh Akbar). Situs ini **bukan** layanan resmi arXiv atau Cornell University.

## Status

Rincian terverifikasi, hasil pengujian, dan koreksi untuk naskah: `docs/STATUS.md`.

| Bagian | Status |
|---|---|
| Frontend 6 halaman (Overview, Research Trends, Categories, Topic Explorer + Topic Detail, Forecast, About), tema terang/gelap, bahasa EN/ID | Selesai |
| Database Firebase Realtime (struktur `public/`), aturan keamanan, backup sebelum migrasi | Selesai |
| Skrip analisis lokal (momentum seluruh topik, statistik kategori) dan migrasi ke Firebase | Selesai |
| Deploy ke Cloudflare (build otomatis dari GitHub) | Selesai; halaman online sudah diperiksa |
| Pipeline pembaruan bulanan dari arXiv API (dijalankan dari komputer pemilik, lihat `docs/MONTHLY_UPDATE.md`) | Selesai dan diuji pada data asli |
| GitHub Actions: pengujian otomatis dan Issue pengingat bulanan | Pengujian otomatis (CI) terbukti hijau; Issue pengingat belum terbukti berjalan pada jadwalnya |
| Pembaruan penuh otomatis di GitHub Actions | Tidak dilakukan (data dan model tidak ada di GitHub) |
| Contoh artikel per topik (3 per topik, tautan ke arXiv) | Selesai dan tampil di website |
| Peta topik UMAP | **Belum ada** (pusat topik hanya tersedia untuk 221 topik model pertama) |

## Arsitektur

- **Frontend:** React, Vite, TypeScript, Tailwind CSS, Apache ECharts, React Router. Membaca data agregat dari Firebase per node (`get()`), tanpa mengunduh data mentah.
- **Database:** Firebase Realtime Database. Browser hanya boleh membaca node publik, tidak boleh menulis (`database.rules.json`).
- **Pengolahan data:** Python (pandas, SQLite, Firebase Admin SDK) dijalankan lokal. Dataset arXiv (Kaggle), SQLite, dan model BERTopic **tidak** disimpan di repository ini.
- **Hosting:** Cloudflare (static assets, konfigurasi di `wrangler.jsonc`).

## Struktur folder

```text
src/                     kode frontend (pages, components, hooks, services/firebase, i18n)
public/                  favicon, robots.txt
data-pipeline/analysis/  export_momentum_all.py, export_category_stats.py (hasil JSON ikut di repo)
data-pipeline/firebase/  migrate_to_public.py
docs/FIREBASE_SCHEMA.md  struktur node Firebase
database.rules.json      aturan keamanan Firebase
wrangler.jsonc           konfigurasi hosting Cloudflare
README_DEPLOYMENT.md     panduan deploy
```

## Menjalankan frontend

Prasyarat: Node.js 20 atau lebih baru.

1. `npm install`
2. Salin `.env.example` menjadi `.env`, lalu isi dengan konfigurasi Web App dari Firebase Console (Project settings, Your apps). Jangan commit `.env`.
3. `npm run dev`, lalu buka `http://localhost:5173`.
4. `npm run build` untuk build produksi (hasil di `dist`).

## Pembaruan bulanan

Lihat `docs/MONTHLY_UPDATE.md`. Ringkasnya: `scripts\run_monthly.ps1` untuk uji coba, `scripts\run_monthly.ps1 -Publish` untuk menerbitkan.

## Memperbarui data secara manual

Dijalankan di komputer yang menyimpan `arxiv.db` dan `arxiv_new.db`. Kunci service account Firebase disimpan **di luar** folder proyek dan dibaca lewat environment variable.

```powershell
# 1. Momentum seluruh topik (hanya membaca proyek sumber)
python data-pipeline\analysis\export_momentum_all.py --source "FOLDER_SUMBER"

# 2. Statistik lima kategori AI; --expect memeriksa total artikel AI unik
python data-pipeline\analysis\export_category_stats.py --source "FOLDER_SUMBER" --expect 631094

# 3. Tulis ke Firebase (membuat backup di folder backups/ lebih dulu)
$env:FIREBASE_SERVICE_ACCOUNT = "LOKASI_FILE_KUNCI.json"
$env:FIREBASE_DATABASE_URL = "https://arxiv-topic-trends-default-rtdb.asia-southeast1.firebasedatabase.app"
python data-pipeline\firebase\migrate_to_public.py --momentum-file data-pipeline\analysis\momentum_all.json --category-file data-pipeline\analysis\category_stats.json --apply
```

Ganti `FOLDER_SUMBER` dan `LOKASI_FILE_KUNCI.json` dengan lokasi milik Anda. Tanpa `--apply`, skrip hanya dry-run dan menulis `public_preview.json`. Skrip membatalkan diri jika data lama tidak lengkap, dan tidak menghapus node lama.

## Catatan hasil penelitian

- Momentum topik = perubahan **pangsa** topik terhadap seluruh artikel AI (12 bulan terakhir dibanding 12 bulan sebelumnya), bukan prediksi jumlah absolut. Topik dengan kurang dari 200 artikel dalam 12 bulan terakhir tidak dinilai.
- Pada backtest topik model pertama, ARIMA memiliki MAE terendah, Prophet di bawah ARIMA tetapi lebih baik dari Naive. Ramalan total 2026–2028 memakai ETS tren teredam, bukan Prophet; skenario atas bukan interval kepercayaan statistik.
- Sekitar 44% artikel 2026 berstatus noise (tidak masuk topik mana pun).
- Tahun 2026 hanya mencakup Januari–Oktober.

## Keamanan

- Kunci service account tidak boleh masuk repository (`.gitignore` sudah memblokir `.env`, `*adminsdk*.json`, `backups/`, model, dan database).
- Jika kunci pernah terunggah atau terbagikan, buat kunci baru di Firebase Console dan hapus yang lama.
- Konfigurasi Web Firebase (`VITE_FIREBASE_*`) memang terlihat di browser; keamanan bergantung pada `database.rules.json`.

## Sumber data dan rujukan

arXiv Dataset (Cornell University) di Kaggle. Daftar rujukan ilmiah ada di halaman About pada situs.
