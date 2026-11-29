"""Hanya MEMBACA Firebase: bandingkan public/ yang sedang tayang dengan hasil susunan dari data lokal.

  python check_public_consistency.py --source "FOLDER_SUMBER" --momentum-file ..\\analysis\\momentum_all.json --category-file ..\\analysis\\category_stats.json
Perlu FIREBASE_SERVICE_ACCOUNT dan FIREBASE_DATABASE_URL (seperti migrate_to_public.py). Tidak menulis apa pun.
"""
import argparse
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "aggregation"))
import build_update as B  # noqa: E402
import series as S  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--source", required=True)
ap.add_argument("--momentum-file", required=True)
ap.add_argument("--category-file", required=True)
a = ap.parse_args()

import firebase_admin  # noqa: E402
from firebase_admin import credentials, db  # noqa: E402

firebase_admin.initialize_app(credentials.Certificate(os.environ["FIREBASE_SERVICE_ACCOUNT"]),
                              {"databaseURL": os.environ["FIREBASE_DATABASE_URL"]})
live = {k: db.reference(f"/public/{k}").get() for k in ("metadata", "yearly_stats", "topic_index")}

csv = pd.read_csv(os.path.join(a.source, "deret_bulanan_1992_2026.csv"), index_col=0, parse_dates=True)
through = csv.index.max()
emerging = S.build_emerging_series(os.path.join(a.source, "arxiv_new.db"), through)
mom = json.load(open(a.momentum_file, encoding="utf-8"))
cats = json.load(open(a.category_file, encoding="utf-8"))["years"]
update = B.build_update(csv, emerging, live["topic_index"] or {}, mom, cats, live["metadata"], through)
diffs = B.compare_public(update, live)

print("Bulan terakhir:", f"{through:%Y-%m}", "| topik disusun:", len(update["topic_index"]), "| topik di Firebase:", len(live["topic_index"] or {}))
print("Jumlah selisih:", len(diffs))
for d in diffs[:15]:
    print(" ", d)
