"""Jumlah artikel per kategori AI per tahun (cs.AI, cs.LG, cs.CL, cs.CV, stat.ML).

Filter sama dengan skrip penelitian (08, 18, 19): abstrak harus lebih dari 50 karakter.
Sumber hanya DIBACA (SQLite mode read-only):
  - arxiv.db       : artikel <= 2022 (paper_categories + paper_dates)
  - arxiv_new.db   : artikel >= 2023 (papers_new, kolom categories), sampai Okt 2026
Satu artikel bisa punya beberapa kategori, jadi jumlah per kategori boleh melebihi 'total'
(total = artikel unik per tahun, harus sama dengan yearly_stats).

  python export_category_stats.py --source "D:\\S5\\Bigdata\\Projek Kelompok" --expect 631094
"""
import argparse, json, pathlib, sqlite3
from collections import Counter, defaultdict

CATS = ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "stat.ML"]
KEYS = [c.replace(".", "_") for c in CATS] + ["total"]

ap = argparse.ArgumentParser()
ap.add_argument("--source", required=True)
ap.add_argument("--last-year", type=int, default=2026)
ap.add_argument("--last-month", type=int, default=10)
ap.add_argument("--expect", type=int, default=None, help="total artikel AI yang diharapkan (mis. 631094)")
ap.add_argument("--out", default="category_stats.json")
a = ap.parse_args()


def ro(name):
    return sqlite3.connect(pathlib.Path(a.source, name).as_uri() + "?mode=ro", uri=True)


ph = ",".join("?" * len(CATS))
years = defaultdict(Counter)
old = ro("arxiv.db")
q1 = ("SELECT d.year, pc.category, COUNT(DISTINCT pc.id) FROM paper_categories pc JOIN paper_dates d ON d.id = pc.id JOIN papers p ON p.id = pc.id "
      f"WHERE pc.category IN ({ph}) AND d.year <= 2022 AND length(p.abstract) > 50 GROUP BY d.year, pc.category")
for y, c, n in old.execute(q1, CATS):
    years[y][c.replace(".", "_")] += n
q2 = ("SELECT d.year, COUNT(DISTINCT pc.id) FROM paper_categories pc JOIN paper_dates d ON d.id = pc.id JOIN papers p ON p.id = pc.id "
      f"WHERE pc.category IN ({ph}) AND d.year <= 2022 AND length(p.abstract) > 50 GROUP BY d.year")
for y, n in old.execute(q2, CATS):
    years[y]["total"] += n

new = ro("arxiv_new.db")
q3 = "SELECT year, categories FROM papers_new WHERE year >= 2023 AND length(abstract) > 50 AND NOT (year = ? AND month > ?)"
for y, cats in new.execute(q3, (a.last_year, a.last_month)):
    own = {c for c in cats.split() if c in CATS}
    if not own:
        continue
    years[y]["total"] += 1
    for c in own:
        years[y][c.replace(".", "_")] += 1

out = {str(y): {k: int(years[y].get(k, 0)) for k in KEYS} for y in sorted(years)}
json.dump({"years": out}, open(a.out, "w", encoding="utf-8"))

grand = sum(v["total"] for v in out.values())
print("Tahun:", min(out), "-", max(out), "| total artikel AI unik:", grand)
for k in KEYS[:-1]:
    print(f"  {k}: {sum(v[k] for v in out.values())}")
if a.expect is not None:
    print("COCOK dengan yang diharapkan" if grand == a.expect else f"TIDAK COCOK: diharapkan {a.expect}, selisih {grand - a.expect}")
print("Ditulis ke", a.out)
