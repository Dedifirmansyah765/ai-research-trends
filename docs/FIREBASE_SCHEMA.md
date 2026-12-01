# Skema Firebase `public/` (v1)

Semua node publik hanya-baca. Penulisan hanya lewat Firebase Admin SDK (pipeline / migrasi).

| Node | Isi | Sumber legacy |
|---|---|---|
| `public/metadata` | total_ai_articles, total_topics (221 model lama + 175 topik baru), coverage, dataset_version, last_updated, noise_share_latest_year, schema_version. `total_articles` hanya ada jika diverifikasi. | `summary`, `meta` |
| `public/yearly_stats/{year}` | `ai_articles`, `partial` (true untuk 2026: Jan–Okt) | `ai_tahunan` |
| `public/topic_index/{id}` | id (`t12` model lama, `e3` topik baru), label, keywords, total, first_year, last_year, momentum | `topics`, `topik_baru_seri`, `momentum` |
| `public/topic_details/{id}` | `yearly` per tahun, rincian momentum | `topics`, `topik_baru_seri` |
| `public/category_stats/{year}` | cs_AI, cs_LG, cs_CL, cs_CV, stat_ML (artikel unik per kategori; satu artikel bisa di beberapa kategori) dan `total` (artikel AI unik) | `export_category_stats.py` (SQLite lokal) |
| `public/topic_examples/{id}` | Maks. 3 contoh artikel per topik (arXiv id, judul, tanggal unggah), artikel 2023 ke atas. Ditulis terpisah oleh `publish_topic_examples.py`; tidak diubah pembaruan bulanan | `export_topic_examples.py` |
| `public/forecasts/annual_forecast` | ETS tren teredam: 2026 aktual/perkiraan, 2027–2028 dasar & atas | `ramalan_total` |
| `public/forecasts/topic_forecast` | momentum (naik/turun, perubahan pangsa) dan topik baru | `momentum`, `topik_baru` |
| `public/forecasts/model_evaluation` | backtest MAE/RMSE/MASE dan validasi | `evaluasi`, `validasi` |

Catatan integritas:
- `momentum = "unknown"` bila topik tidak ada di daftar momentum. Nilai tidak dikarang.
- `category_stats` dibuat dari SQLite lokal dengan `export_category_stats.py` dan diverifikasi terhadap `yearly_stats`.
- Momentum = perubahan **pangsa** terhadap seluruh artikel AI, bukan pertumbuhan jumlah absolut.
