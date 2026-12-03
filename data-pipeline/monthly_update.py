"""Pembaruan bulanan AI Research Trends (jalur A: dijalankan dari komputer sendiri).

Urutan tahap, tiap tahap punya gerbang pemeriksaan; jika gagal, berhenti dan tidak melanjutkan:
  0 prasyarat berkas -> 1 gerbang regresi (hitung ulang data lama harus sama persis dengan CSV)
  2 ambil artikel baru -> 3 embedding + penetapan topik 2 tahap + validasi
  (--dry-run berhenti di sini; tidak ada yang ditulis)
  4 cadangan DB + tambah data (satu transaksi) -> 5 deret bulanan baru (+ cadangan CSV)
  6 momentum dan statistik kategori -> 7 susun public/ + pemeriksaan kewajaran -> 8 terbitkan ke Firebase (--publish)
"""
import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
for _sub in ("ingestion", "topic_model", "storage", "aggregation", "publish"):
    sys.path.insert(0, os.path.join(HERE, _sub))
import arxiv_fetch as F  # noqa: E402
import assign_topics as T  # noqa: E402
import snapshot_fetch as SN  # noqa: E402
import build_update as BU  # noqa: E402
import series as SE  # noqa: E402
import sqlite_store as ST  # noqa: E402

NEEDED = ["arxiv_new.db", "deret_bulanan_1992_2026.csv", "umap_model.pkl", "hdbscan_model.pkl", "cluster_to_topic.json",
          "umap_baru.pkl", "hdbscan_baru.pkl", "cluster_to_etopic.json"]


class PipelineError(RuntimeError):
    pass


def log(msg):
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


def sanity_check(update, prev_meta, prev_keys):
    problems = []
    if set(update["topic_index"]) != set(prev_keys):
        problems.append("himpunan ID topik berubah (seharusnya tetap)")
    if update["metadata"]["total_ai_articles"] < int(prev_meta.get("total_ai_articles", 0)):
        problems.append("total artikel AI turun")
    if update["metadata"]["total_ai_articles"] <= 0:
        problems.append("total artikel AI nol")
    if any(v["ai_articles"] < 0 for v in update["yearly_stats"].values()):
        problems.append("ada jumlah tahunan negatif")
    if not update["category_stats"]:
        problems.append("statistik kategori kosong")
    return problems


def run(a, deps=None):
    deps = deps or {}
    db = os.path.join(a.source, "arxiv_new.db")
    csvp = os.path.join(a.source, "deret_bulanan_1992_2026.csv")
    os.makedirs(a.work_dir, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    report = {"started": stamp, "status": "mulai"}

    # 0-1: prasyarat dan gerbang regresi
    if "models" not in deps:
        miss = [n for n in NEEDED if not os.path.exists(os.path.join(a.source, n))]
        if miss:
            raise PipelineError(f"berkas tidak ditemukan di {a.source}: {miss}")
    prev = pd.read_csv(csvp, index_col=0, parse_dates=True)
    prev_through = prev.index.max()
    sample, n = SE.verify_against_csv(prev, SE.build_topic_series(db, prev_through))
    if n:
        raise PipelineError(f"gerbang regresi gagal: {n} selisih antara DB dan CSV, contoh {sample[:3]}")
    log(f"gerbang regresi lulus (CSV sampai {prev_through:%Y-%m}, 0 selisih)")

    # 2: ambil artikel baru
    since = dt.datetime.strptime(a.since, "%Y-%m-%d") if a.since else F.watermark(db, a.overlap_days)
    until = dt.datetime.strptime(a.until, "%Y-%m-%d") if a.until else deps.get("now", dt.datetime.utcnow().replace(second=0, microsecond=0))
    snap = getattr(a, "snapshot", None)
    if snap and "fetch" not in deps:
        deps = dict(deps, fetch=lambda s, u: SN.fetch_from_snapshot(snap, s, u, log=log))
    fetch = deps.get("fetch") or (lambda s, u: F.fetch_new(
        s, u, F.make_http_get(retries=a.retries, log=log), F.RateLimiter(3.0), page=a.page_size,
        cache_dir=os.path.join(a.work_dir, "fetch_cache")))
    recs = fetch(since, until)
    log(f"{'snapshot' if snap else 'arXiv'} mengembalikan {len(recs)} artikel AI untuk {since:%Y-%m-%d} sampai {until:%Y-%m-%d}")
    report["fetched"] = len(recs)
    have = ST.existing_ids(db, [r["id"] for r in recs])
    recs = [r for r in recs if r["id"] not in have]
    log(f"diambil sejak {since:%Y-%m-%d}: {len(recs)} artikel baru")
    stale = SE.last_complete_month(db) > prev_through
    if not recs and not stale and not a.force:
        report["status"] = "tidak ada yang baru"
        log("tidak ada artikel baru dan data lokal sudah sinkron; selesai")
        return report

    # 3: embedding, penetapan topik, validasi
    assigned = None
    if recs:
        models = deps.get("models") or T.TopicModels.load(a.source)
        embed = deps.get("embed") or T.embed_abstracts
        assign = deps.get("assign") or T.assign_two_stage
        emb = embed([r["abstract"] for r in recs])
        topic, strength, noise_idx, etopic = assign(emb, models)
        noise = T.validate_assignment(topic, etopic, models)
        assigned = (emb, topic, strength, noise_idx, etopic)
        months = pd.Series([f"{r['year']}-{r['month']:02d}" for r in recs]).value_counts().sort_index().to_dict()
        report.update({"new_articles": len(recs), "by_month": months, "noise_share_stage1": round(noise, 3),
                       "stage2_assigned": int((np.asarray(etopic) != -1).sum())})
        log(f"topik ditetapkan; noise tahap 1 {noise:.1%}; per bulan {months}")
    if a.dry_run:
        report["status"] = "dry-run selesai (tidak ada yang ditulis)"
        _save(report, a.work_dir, stamp)
        return report
    if not a.confirm_backup:
        raise PipelineError("tambahkan --confirm-backup setelah Anda menyalin arxiv_new.db secara manual")

    # 4: cadangan + tambah data atomik
    if assigned:
        emb, topic, strength, noise_idx, etopic = assigned
        bk = ST.backup_db(db, os.path.join(a.work_dir, "backups"))
        added = ST.append_batch(db, recs, topic, strength, noise_idx, etopic)
        shard = os.path.join(a.work_dir, "emb_updates")
        os.makedirs(shard, exist_ok=True)
        np.save(os.path.join(shard, f"emb_{stamp}.npy"), emb)
        pd.Series([r["id"] for r in recs], name="id").to_csv(os.path.join(shard, f"ids_{stamp}.csv"), index=False)
        report.update({"db_backup": bk, "added": added})
        log(f"DB: {added} artikel ditambahkan (cadangan {bk})")

    # 5: deret bulanan baru
    through = SE.last_complete_month(db)
    rebuilt = SE.build_topic_series(db, through)
    sample, n = SE.verify_against_csv(prev, rebuilt)
    if n and not a.accept_revisions:
        raise PipelineError(f"bulan lama berubah setelah data baru masuk ({n} selisih, contoh {sample[:3]}); "
                            "periksa, atau jalankan lagi dengan --accept-revisions. DB sudah memuat data baru; CSV dan Firebase belum diubah.")
    series = SE.extend_series(prev, rebuilt)
    csv_bk = os.path.join(a.work_dir, "backups", f"deret_{stamp}.csv")
    os.makedirs(os.path.dirname(csv_bk), exist_ok=True)
    shutil.copy2(csvp, csv_bk)
    series.to_csv(csvp)
    total = int(series["TOTAL"].sum())
    log(f"deret bulanan diperbarui sampai {through:%Y-%m}; total artikel AI {total}")

    # 6: momentum dan kategori
    ex = deps.get("exports") or _run_exports
    mom, cats = ex(a, through, total)

    # 7: susun public/ dan periksa kewajaran
    live = deps["read_live"]() if "read_live" in deps else _live()
    emerging = SE.build_emerging_series(db, through)
    update = BU.build_update(series, emerging, live["topic_index"], mom, cats, live["metadata"], through, a.dataset_version)
    problems = sanity_check(update, live["metadata"], live["topic_index"].keys())
    if problems:
        raise PipelineError("pemeriksaan kewajaran gagal: " + "; ".join(problems))
    report.update({"through": f"{through:%Y-%m}", "total_ai_articles": total})
    with open(os.path.join(a.work_dir, f"public_update_{stamp}.json"), "w", encoding="utf-8") as f:
        json.dump(update, f, ensure_ascii=False)

    # 8: terbitkan
    if a.publish:
        pub = deps.get("publisher") or _publisher()
        report["public_backup"] = pub(update, os.path.join(a.work_dir, "backups"))
        report["status"] = "diterbitkan ke Firebase"
        log("public/ diterbitkan")
    else:
        report["status"] = "siap diterbitkan (belum --publish)"
        log("selesai tanpa menerbitkan; ulangi dengan --publish")
    _save(report, a.work_dir, stamp)
    return report


def _save(report, work, stamp):
    with open(os.path.join(work, f"report_{stamp}.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1, default=str)


def _run_exports(a, through, total):
    ana = os.path.join(HERE, "analysis")
    mom_p, cat_p = os.path.join(a.work_dir, "momentum_all.json"), os.path.join(a.work_dir, "category_stats.json")
    r1 = subprocess.run([sys.executable, os.path.join(ana, "export_momentum_all.py"), "--source", a.source,
                         "--last", f"{through:%Y-%m-01}", "--out", mom_p], capture_output=True, text=True)
    r2 = subprocess.run([sys.executable, os.path.join(ana, "export_category_stats.py"), "--source", a.source,
                         "--last-year", str(through.year), "--last-month", str(through.month),
                         "--expect", str(total), "--out", cat_p], capture_output=True, text=True)
    if r1.returncode or r2.returncode or "TIDAK COCOK" in r2.stdout:
        raise PipelineError("ekspor momentum/kategori gagal:\n" + r1.stderr[-300:] + r2.stdout[-300:] + r2.stderr[-300:])
    return json.load(open(mom_p, encoding="utf-8")), json.load(open(cat_p, encoding="utf-8"))["years"]


def _live():
    import firebase_publish as FP
    return FP.read_live()


def _publisher():
    import firebase_publish as FP
    return FP.publish


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", required=True, help="folder berisi arxiv_new.db, CSV, dan model")
    p.add_argument("--work-dir", default="pipeline_runs", help="laporan, cadangan, dan embedding bulanan")
    p.add_argument("--snapshot", default=None, help="berkas snapshot Kaggle (JSON per baris) sebagai pengganti API arXiv")
    p.add_argument("--since")
    p.add_argument("--until")
    p.add_argument("--overlap-days", type=int, default=3)
    p.add_argument("--retries", type=int, default=8, help="percobaan ulang saat arXiv membatasi (429/5xx)")
    p.add_argument("--page-size", type=int, default=1000, help="hasil per permintaan (maks resmi 2000)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--confirm-backup", action="store_true")
    p.add_argument("--publish", action="store_true")
    p.add_argument("--accept-revisions", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--dataset-version", default=None)
    return p.parse_args(argv)


if __name__ == "__main__":
    try:
        run(parse_args())
    except (PipelineError, F.ArxivError) as e:
        print("DIBATALKAN:", e)
        sys.exit(2)
