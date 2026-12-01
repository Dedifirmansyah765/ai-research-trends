"""Contoh artikel per topik dari arxiv_new.db (artikel 2023 ke atas). Hanya MEMBACA database.

Model pertama (t0..t220): artikel dengan kekuatan keanggotaan topik tertinggi.
Topik baru (e0..e174)   : artikel terbaru (tidak ada skor keanggotaan di database).
Hanya bulan yang sudah lengkap (sampai --last). Yang disimpan: id arXiv, judul, tanggal unggah.

  python export_topic_examples.py --source "FOLDER_SUMBER" --last 2026-10-01
"""
import argparse
import json
import pathlib
import sqlite3

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--source", required=True)
ap.add_argument("--last", default="2026-10-01")
ap.add_argument("--per-topic", type=int, default=3)
ap.add_argument("--out", default="topic_examples.json")
a = ap.parse_args()

LAST = pd.Timestamp(a.last)
cut = LAST.year * 12 + LAST.month
con = sqlite3.connect(pathlib.Path(a.source, "arxiv_new.db").as_uri() + "?mode=ro", uri=True)

Q_T = ("SELECT topic, id, title, created FROM (SELECT t.topic AS topic, p.id AS id, p.title AS title, p.created AS created, "
       "ROW_NUMBER() OVER (PARTITION BY t.topic ORDER BY t.strength DESC, p.created DESC, p.id) AS rn "
       "FROM paper_topics_new t JOIN papers_new p ON p.id = t.id WHERE t.topic >= 0 AND p.year * 12 + p.month <= ?) "
       "WHERE rn <= ? ORDER BY topic, rn")
Q_E = ("SELECT etopic, id, title, created FROM (SELECT t.etopic AS etopic, p.id AS id, p.title AS title, p.created AS created, "
       "ROW_NUMBER() OVER (PARTITION BY t.etopic ORDER BY p.created DESC, p.id) AS rn "
       "FROM paper_topics_emerging t JOIN papers_new p ON p.id = t.id WHERE t.etopic >= 0 AND p.year * 12 + p.month <= ?) "
       "WHERE rn <= ? ORDER BY etopic, rn")

out = {}
for prefix, q in (("t", Q_T), ("e", Q_E)):
    for topic, i, title, created in con.execute(q, (cut, a.per_topic)):
        out.setdefault(f"{prefix}{topic}", []).append({"id": i, "title": " ".join((title or "").split()), "created": created})
json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
print("Topik dengan contoh:", len(out), "| model pertama:", sum(k[0] == "t" for k in out), "| topik baru:", sum(k[0] == "e" for k in out))
print("Total artikel contoh:", sum(len(v) for v in out.values()), "| sampai", f"{LAST:%Y-%m}")
print("Ditulis ke", a.out)
