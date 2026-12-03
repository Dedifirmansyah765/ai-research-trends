# Pembaruan Data Bulanan

Pembaruan dijalankan **dari komputer pemilik proyek**, karena `arxiv_new.db`, `arxiv.db`, dan model BERTopic (`*.pkl`) tidak ada di GitHub. GitHub hanya menjalankan pengujian otomatis (`ci.yml`) dan membuat Issue pengingat setiap tanggal 3 (`monthly-reminder.yml`).

## Alur

`arXiv API → buang abstrak ≤ 50 karakter dan duplikat → embedding (all-MiniLM-L6-v2) → penetapan topik 2 tahap (221 + 175 topik, model tidak dilatih ulang) → tambah ke arxiv_new.db (satu transaksi, dengan cadangan) → deret bulanan → momentum dan statistik kategori → susun public/ → terbitkan ke Firebase`

## Menjalankan

1. Salin manual `arxiv_new.db` dan `deret_bulanan_1992_2026.csv` ke folder cadangan.
2. Uji coba (tidak menulis apa pun): `scripts\run_monthly.ps1`
3. Jika hasilnya wajar (noise tahap 1 sekitar 40–45%, artikel baru per bulan masuk akal): `scripts\run_monthly.ps1 -Publish`
4. Buka website, tekan Ctrl+Shift+R, periksa Overview, About, dan Categories.

Pilihan lanjutan ada di `python data-pipeline\monthly_update.py --help` (`--since`, `--until`, `--force`, `--retries`, `--page-size`, `--accept-revisions`).

## Jika arXiv API menolak (HTTP 403)

429 berarti dibatasi sementara; pipeline menunggu dan mencoba lagi. **403 berarti akses ditolak** (sistem deteksi robot arXiv, kadang karena proxy yang dipakai bersama). Jangan mengulang terus-menerus dan jangan berganti jaringan untuk menembusnya. Pilihannya:

1. Buka `https://export.arxiv.org/api/query?search_query=cat:cs.LG&max_results=1` di browser. Jika tampil Access Denied, tunggu, atau hubungi dukungan arXiv dengan menyebut alamat IP Anda.
2. Pakai jalur tanpa API: unduh snapshot Kaggle yang lebih baru dari yang sudah ada, lalu jalankan `scripts\run_monthly.ps1 -Snapshot "LOKASI\arxiv-metadata-oai-snapshot.json"` (uji coba), dan tambahkan `-Publish` jika hasilnya wajar. Alur selanjutnya (topik, database, agregasi, Firebase) sama persis.

## Gerbang pemeriksaan (proses berhenti jika gagal)

| Gerbang | Arti jika gagal |
|---|---|
| Regresi: hitung ulang data lama dari DB harus sama persis dengan CSV | DB dan CSV tidak konsisten; jangan lanjut. |
| ID topik harus dikenal dan proporsi noise 20–70% | Penetapan topik tidak konsisten dengan model penelitian. |
| Tambah data dalam satu transaksi | Kegagalan di tengah tidak meninggalkan data setengah jadi. |
| Bulan lama tidak berubah setelah data baru masuk | Ada artikel yang terlambat muncul; periksa lalu `--accept-revisions` jika wajar. |
| Total kategori harus sama dengan total artikel AI | Skrip kategori tidak sinkron (mis. filter abstrak hilang). |
| Pemeriksaan kewajaran public/ (ID topik tetap, total tidak turun) | Hasil susunan mencurigakan; tidak diterbitkan. |

Pesan `DIBATALKAN:` berarti gerbang bekerja, bukan kerusakan. Jangan jalankan ulang sebelum membaca penyebabnya.

## Aturan penting

- Hanya **bulan yang sudah lengkap** dihitung. Artikel bulan berjalan disimpan di database tetapi baru masuk statistik setelah bulan berikutnya mulai.
- Jika proses berhenti **setelah** data masuk database tetapi **sebelum** penerbitan, jalankan ulang dengan `--force`. Tanpa itu pipeline menjawab "tidak ada artikel baru" dan tidak menerbitkan.
- Contoh artikel per topik (`public/topic_examples`) tidak diperbarui otomatis. Segarkan sesekali dengan `data-pipeline\analysis\export_topic_examples.py` lalu `data-pipeline\publish\publish_topic_examples.py`.
- `migrate_to_public.py` menimpa seluruh node `public/`, termasuk `topic_examples`; jangan dipakai setelah contoh artikel terbit.
- Node `public/forecasts` (ramalan, backtest, validasi) tidak diubah oleh pembaruan bulanan. Ramalan hanya diperbarui lewat proses penelitian yang disengaja.
- Jika arXiv menjawab 429, pipeline menunggu dan mencoba lagi (hormati `Retry-After`); unduhan yang berhasil disimpan di `fetch_cache` dan dipakai ulang.

## Berkas yang dihasilkan di `pipeline_runs`

`report_*.json` (ringkasan run), `run_*.log`, `backups/` (cadangan DB, CSV, dan `public/` sebelum terbit), `public_update_*.json`, `emb_updates/` (embedding bulanan untuk pelatihan ulang di masa depan), `fetch_cache/`.

## Pelatihan ulang model

Tidak dilakukan tiap bulan. Pelatihan ulang BERTopic adalah proses penelitian terencana. Jika ditemukan kandidat topik baru, evaluasi secara terpisah sebelum mengubah 396 topik utama.
