"""Migrasi node Firebase lama -> struktur `public/` (lihat docs/FIREBASE_SCHEMA.md).

Aman secara default:
  - DRY-RUN: hanya menulis pratinjau ke public_preview.json.
  - --apply : membuat backup JSON seluruh node lama + public lama, lalu menulis
              `public` dalam SATU permintaan atomic. Node lama TIDAK dihapus.

Kredensial dari environment (jangan hardcode):
  FIREBASE_SERVICE_ACCOUNT  = path file service account (kunci BARU, bukan yang bocor)
  FIREBASE_DATABASE_URL     = https://arxiv-topic-trends-default-rtdb.asia-southeast1.firebasedatabase.app
"""
import argparse, datetime as dt, json, os, sys

LEGACY = ["summary", "ai_tahunan", "category_counts", "topics", "topik_baru_seri",
          "ramalan_total", "validasi", "momentum", "topik_baru", "evaluasi", "meta"]
SCHEMA_VERSION = 1


def keywords(name):
    parts = str(name or "").split("_")
    if parts and parts[0].lstrip("-").isdigit():
        parts = parts[1:]
    return [p.strip() for p in parts if p.strip()]


def as_dict(x):
    return x if isinstance(x, dict) else {}


def momentum_map(mom):
    """Hanya topik yang ada di daftar momentum lama; sisanya 'unknown' (tidak dikarang)."""
    out = {}
    for lst, direction in ((as_dict(mom).get("naik") or [], "increasing"),
                           (as_dict(mom).get("turun") or [], "decreasing")):
        for r in lst:
            key = ("e" if r.get("jenis") == "baru" else "t") + str(r.get("id"))
            out[key] = {"direction": direction, "share_change_pp": r.get("perubahan_poin"),
                        "articles_12m": r.get("artikel_12bln")}
    return out


def build_public(L, total_articles, mom_override=None):
    topics_old, topics_new = as_dict(L.get("topics")), as_dict(L.get("topik_baru_seri"))
    mom = mom_override["topics"] if mom_override else momentum_map(L.get("momentum"))
    summ, meta = as_dict(L.get("summary")), as_dict(L.get("meta"))
    index, details = {}, {}
    for source, src in (("legacy_model", topics_old), ("emerging_model", topics_new)):
        for key, v in src.items():
            years = {y: int(n) for y, n in as_dict(v.get("tahun")).items()}
            nz = [int(y) for y, n in years.items() if n > 0]
            m = mom.get(key, {"direction": "unknown"})
            index[key] = {"id": key, "source": source,
                          "label": v.get("label") or v.get("nama_bertopic") or key,
                          "keywords": keywords(v.get("nama_bertopic")),
                          "total": int(v.get("total", 0)),
                          "first_year": min(nz) if nz else None, "last_year": max(nz) if nz else None,
                          "momentum": m["direction"],
                          "share_change_pp": m.get("share_change_pp"),
                          "spark": [years.get(str(y), 0) for y in range(2015, 2027)]}
            details[key] = {"yearly": years, "momentum": m}
    yearly = {y: {"ai_articles": int(n), "partial": y == "2026"}
              for y, n in as_dict(L.get("ai_tahunan")).items()}
    n_old, n_new = len(topics_old), len(topics_new)
    metadata = {"total_articles": total_articles,  # None sampai diverifikasi (COUNT(*) arxiv_new.db)
                "total_ai_articles": summ.get("total_ai_1992_2026"),
                "total_topics": n_old + n_new, "topics_legacy_model": n_old, "topics_emerging_model": n_new,
                "coverage_start": 1992, "coverage_end": summ.get("data_hingga"),
                "dataset_version": meta.get("sumber_data"), "last_updated": meta.get("diperbarui"),
                "noise_share_latest_year": summ.get("noise_2026"),
                "momentum_method": (mom_override or {}).get("method"), "schema_version": SCHEMA_VERSION}
    return {"metadata": {k: v for k, v in metadata.items() if v is not None},
            "yearly_stats": yearly, "topic_index": index, "topic_details": details,
            "forecasts": {"annual_forecast": L.get("ramalan_total"),
                          "topic_forecast": {"momentum": L.get("momentum"), "emerging": L.get("topik_baru")},
                          "model_evaluation": {"backtest": L.get("evaluasi"), "validation": L.get("validasi")}}}
    # category_stats SENGAJA tidak dibuat: data lama bukan lima kategori AI sampai 2026.


def main():
    import firebase_admin
    from firebase_admin import credentials, db
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--total-articles", type=int, default=None,
                    help="Total arXiv v312 dari SELECT COUNT(*) (jangan diisi dari perkiraan)")
    ap.add_argument("--momentum-file", default=None, help="momentum_all.json dari analysis/export_momentum_all.py")
    ap.add_argument("--category-file", default=None, help="category_stats.json dari analysis/export_category_stats.py")
    a = ap.parse_args()
    key, url = os.environ.get("FIREBASE_SERVICE_ACCOUNT"), os.environ.get("FIREBASE_DATABASE_URL")
    if not key or not url:
        sys.exit("Set FIREBASE_SERVICE_ACCOUNT dan FIREBASE_DATABASE_URL.")
    firebase_admin.initialize_app(credentials.Certificate(key), {"databaseURL": url})
    L = {k: db.reference("/" + k).get() for k in LEGACY}
    missing = [k for k, v in L.items() if v is None]
    if missing:
        print("PERINGATAN node kosong:", missing)
    mo = json.load(open(a.momentum_file, encoding="utf-8")) if a.momentum_file else None
    pub = build_public(L, a.total_articles, mo)
    if a.category_file:
        cs = json.load(open(a.category_file, encoding="utf-8"))["years"]
        bad = [y for y, v in cs.items() if str(pub["yearly_stats"].get(y, {}).get("ai_articles")) != str(v["total"])]
        print("Tahun dengan total kategori != yearly_stats:", bad or "tidak ada")
        pub["category_stats"] = cs
    if not pub["topic_index"] or not pub["yearly_stats"]:
        sys.exit("Dibatalkan: topic_index atau yearly_stats kosong, data lama tidak lengkap.")
    print("topik:", len(pub["topic_index"]), "| tahun:", len(pub["yearly_stats"]))
    with open("public_preview.json", "w", encoding="utf-8") as f:
        json.dump(pub, f, ensure_ascii=False)
    if not a.apply:
        print("DRY-RUN selesai -> public_preview.json (tambahkan --apply untuk menulis)")
        return
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
    os.makedirs("backups", exist_ok=True)
    path = f"backups/firebase_backup_{stamp}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"legacy": L, "public_before": db.reference("/public").get()}, f, ensure_ascii=False)
    print("Backup:", path)
    db.reference("/").update({"public": pub})   # satu permintaan atomic
    print("public/ ditulis. Node lama tidak diubah.")


if __name__ == "__main__":
    main()
