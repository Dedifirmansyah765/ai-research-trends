"""Hitung momentum pangsa 12 bulan untuk SEMUA topik (bukan hanya 20 teratas/terbawah).

Logika sama dengan 29_unify_and_prepare.py: perubahan PANGSA topik terhadap seluruh artikel AI,
12 bulan terakhir (Nov 2025-Okt 2026) dibanding 12 bulan sebelumnya. Ini momentum, bukan prediksi.
Folder sumber hanya DIBACA (SQLite mode read-only), proyek lama tidak diubah.

  python export_momentum_all.py --source "D:\\S5\\Bigdata\\Projek Kelompok"
"""
import argparse, json, os, pathlib, sqlite3
import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--source", required=True)
ap.add_argument("--last", default="2026-10-01")
ap.add_argument("--min-articles", type=int, default=200, help="minimum artikel 12 bulan terakhir (sama dengan MINA lama)")
ap.add_argument("--threshold", type=float, default=0.05, help="batas |perubahan pangsa| dalam poin persentase untuk 'stable'")
ap.add_argument("--out", default="momentum_all.json")
a = ap.parse_args()
LAST = pd.Timestamp(a.last)

s = pd.read_csv(os.path.join(a.source, "deret_bulanan_1992_2026.csv"), index_col=0, parse_dates=True)
s.columns = [c if c == "TOTAL" else int(c) for c in s.columns]
tcols = [c for c in s.columns if c not in ("TOTAL", -1)]
tot = s["TOTAL"]

db = pathlib.Path(a.source, "arxiv_new.db").as_uri() + "?mode=ro"
con = sqlite3.connect(db, uri=True)
q = ("SELECT t.etopic AS etopic, p.year AS year, p.month AS month, COUNT(*) AS n "
     "FROM paper_topics_emerging t JOIN papers_new p ON t.id = p.id "
     "WHERE t.etopic <> -1 AND p.year * 12 + p.month <= ? GROUP BY t.etopic, p.year, p.month")
em = pd.read_sql(q, con, params=(LAST.year * 12 + LAST.month,))
em["ds"] = pd.to_datetime(dict(year=em.year, month=em.month, day=1))
epiv = (em.pivot_table(index="ds", columns="etopic", values="n", aggfunc="sum")
        .reindex(pd.date_range("2023-01-01", LAST, freq="MS")).fillna(0))

w1 = pd.date_range(LAST - pd.DateOffset(months=11), LAST, freq="MS")
w0 = pd.date_range(LAST - pd.DateOffset(months=23), LAST - pd.DateOffset(months=12), freq="MS")
t1, t0 = float(tot.loc[w1].sum()), float(tot.loc[w0].sum())

rows = [("t", int(t), float(s.loc[w1, t].sum()), float(s.loc[w0, t].sum())) for t in tcols]
rows += [("e", int(t), float(epiv.loc[w1, t].sum()), float(epiv.loc[w0, t].sum())) for t in epiv.columns]

topics, deltas = {}, []
for kind, i, n1, n0 in rows:
    delta = (n1 / t1 - n0 / t0) * 100
    if n1 < a.min_articles:
        d = "insufficient_data"
    else:
        d = "increasing" if delta > a.threshold else "decreasing" if delta < -a.threshold else "stable"
        deltas.append(delta)
    topics[f"{kind}{i}"] = {"direction": d, "share_change_pp": round(delta, 3),
                            "articles_12m": int(n1), "share_pct": round(n1 / t1 * 100, 3)}

out = {"method": {"definition": "share change vs all AI articles, last 12 months vs previous 12 months",
                  "window_recent": f"{w1[0]:%Y-%m}..{w1[-1]:%Y-%m}", "window_previous": f"{w0[0]:%Y-%m}..{w0[-1]:%Y-%m}",
                  "min_articles_12m": a.min_articles, "stable_threshold_pp": a.threshold},
       "topics": topics}
json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)

cnt = pd.Series([v["direction"] for v in topics.values()]).value_counts()
print("Topik:", len(topics), "\n", cnt.to_string())
print("Persentil perubahan pangsa (poin):", {p: round(float(np.percentile(deltas, p)), 3) for p in (5, 25, 50, 75, 95)})
print("Ditulis ke", a.out)
