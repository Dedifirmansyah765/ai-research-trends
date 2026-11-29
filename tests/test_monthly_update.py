import argparse
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "data-pipeline"))
import monthly_update as M  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "data-pipeline", "storage"))


class Models:
    map1 = {0: 0, 1: 1}
    map2 = {0: 3}


def make_source():
    d = tempfile.mkdtemp()
    c = sqlite3.connect(os.path.join(d, "arxiv_new.db"))
    c.executescript("""CREATE TABLE papers_new(id TEXT PRIMARY KEY,title TEXT,abstract TEXT,categories TEXT,created TEXT,year INT,month INT);
    CREATE TABLE paper_topics_new(id TEXT,topic INT,strength REAL);CREATE TABLE paper_topics_emerging(id TEXT,etopic INT);""")
    rows = [("a", "2023-01-05", 2023, 1, 0), ("b", "2023-01-09", 2023, 1, 1), ("c", "2023-02-20", 2023, 2, -1),
            ("d", "2023-03-02", 2023, 3, 0)]
    for i, cr, y, m, t in rows:
        c.execute("INSERT INTO papers_new VALUES (?,?,?,?,?,?,?)", (i, "t", "x" * 60, "cs.LG", cr, y, m))
        c.execute("INSERT INTO paper_topics_new VALUES (?,?,?)", (i, t, 0.5))
    c.execute("INSERT INTO paper_topics_emerging VALUES ('c',3)")
    c.commit()
    c.close()
    idx = pd.to_datetime(["2022-12-01", "2023-01-01", "2023-02-01"])
    df = pd.DataFrame({"-1": [4, 0, 1], "0": [3, 1, 0], "1": [1, 1, 0]}, index=idx, dtype=float)
    df["TOTAL"] = df.sum(axis=1)
    df.to_csv(os.path.join(d, "deret_bulanan_1992_2026.csv"))
    return d


def new_rec(i, y=2023, m=3, day=10):
    return {"id": i, "title": "t", "abstract": "y" * 60, "categories": "cs.LG", "created": f"{y}-{m:02d}-{day:02d}", "year": y, "month": m}


def args(src, **kw):
    d = dict(source=src, work_dir=os.path.join(src, "runs"), since="2023-03-01", until="2023-04-15", overlap_days=3,
             dry_run=False, retries=3, page_size=1000, confirm_backup=True, publish=True, accept_revisions=False, force=False, dataset_version="v-test")
    d.update(kw)
    return argparse.Namespace(**d)


def deps(recs, published):
    live = {"metadata": {"total_ai_articles": 5, "total_topics": 2},
            "topic_index": {"t0": {"label": "L0", "keywords": ["k"]}, "t1": {"label": "L1", "keywords": []}, "e3": {"label": "E3", "keywords": []}}}
    return {
        "models": Models(), "fetch": lambda s, u: list(recs),
        "embed": lambda texts: np.zeros((len(texts), 4)),
        "assign": lambda emb, m: (np.array([0] * (len(emb) - 1) + [-1])[: len(emb)], np.ones(len(emb)),
                                  np.array([len(emb) - 1]), np.array([3])),
        "exports": lambda a, through, total: ({"method": {"k": 1}, "topics": {"t0": {"direction": "stable", "share_change_pp": 0.0}}},
                                              {"2023": {"cs_LG": total, "total": total}}),
        "read_live": lambda: live,
        "publisher": lambda upd, bk: published.append(upd) or "backup.json",
    }


class T(unittest.TestCase):
    def test_end_to_end_and_idempotent(self):
        src = make_source()
        pub = []
        recs = [new_rec("n1", 2023, 3, 10), new_rec("n2", 2023, 4, 5), new_rec("n3", 2023, 4, 6)]
        rep = M.run(args(src), deps(recs, pub))
        self.assertEqual(rep["status"], "diterbitkan ke Firebase")
        self.assertEqual(rep["added"], 3)
        c = sqlite3.connect(os.path.join(src, "arxiv_new.db"))
        self.assertEqual(c.execute("SELECT COUNT(*) FROM papers_new").fetchone()[0], 7)
        c.close()
        csv = pd.read_csv(os.path.join(src, "deret_bulanan_1992_2026.csv"), index_col=0, parse_dates=True)
        self.assertEqual(str(csv.index.max())[:7], "2023-03")            # April belum lengkap (artikel terbaru 6 April)
        self.assertEqual(csv.loc["2023-03-01", "TOTAL"], 2)             # artikel 'd' + 'n1'
        self.assertEqual(len(pub), 1)
        self.assertEqual(pub[0]["metadata"]["total_ai_articles"], int(csv["TOTAL"].sum()))
        self.assertEqual(pub[0]["metadata"]["dataset_version"], "v-test")
        self.assertTrue(os.listdir(os.path.join(src, "runs", "backups")))
        # ulangi dengan artikel yang sama: tidak ada yang baru
        pub2 = []
        rep2 = M.run(args(src), deps(recs, pub2))
        self.assertEqual(rep2["status"], "tidak ada yang baru")
        self.assertEqual(pub2, [])

    def test_dry_run_writes_nothing(self):
        src = make_source()
        before = open(os.path.join(src, "deret_bulanan_1992_2026.csv")).read()
        rep = M.run(args(src, dry_run=True, publish=False), deps([new_rec("n1")], []))
        self.assertTrue(rep["status"].startswith("dry-run"))
        c = sqlite3.connect(os.path.join(src, "arxiv_new.db"))
        self.assertEqual(c.execute("SELECT COUNT(*) FROM papers_new").fetchone()[0], 4)
        c.close()
        self.assertEqual(open(os.path.join(src, "deret_bulanan_1992_2026.csv")).read(), before)

    def test_regression_gate_blocks_everything(self):
        src = make_source()
        p = os.path.join(src, "deret_bulanan_1992_2026.csv")
        df = pd.read_csv(p, index_col=0, parse_dates=True)
        df.loc["2023-01-01", "0"] = 99
        df.to_csv(p)
        with self.assertRaises(M.PipelineError):
            M.run(args(src), deps([new_rec("n1")], []))
        c = sqlite3.connect(os.path.join(src, "arxiv_new.db"))
        self.assertEqual(c.execute("SELECT COUNT(*) FROM papers_new").fetchone()[0], 4)
        c.close()

    def test_requires_backup_confirmation(self):
        src = make_source()
        with self.assertRaises(M.PipelineError):
            M.run(args(src, confirm_backup=False), deps([new_rec("n1")], []))

    def test_sanity_check(self):
        upd = {"topic_index": {"t0": 1}, "metadata": {"total_ai_articles": 3}, "yearly_stats": {"2023": {"ai_articles": 3}}, "category_stats": {"2023": {}}}
        self.assertEqual(M.sanity_check(upd, {"total_ai_articles": 3}, ["t0"]), [])
        self.assertTrue(M.sanity_check(upd, {"total_ai_articles": 9}, ["t0"]))
        self.assertTrue(M.sanity_check(upd, {"total_ai_articles": 3}, ["t0", "t9"]))


if __name__ == "__main__":
    unittest.main()
