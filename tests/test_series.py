import os
import sqlite3
import sys
import tempfile
import unittest

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "data-pipeline", "aggregation"))
import series as S


def make_db():
    d = tempfile.mkdtemp()
    p = os.path.join(d, "arxiv_new.db")
    c = sqlite3.connect(p)
    c.executescript("""CREATE TABLE papers_new(id TEXT PRIMARY KEY,title TEXT,abstract TEXT,categories TEXT,created TEXT,year INT,month INT);
    CREATE TABLE paper_topics_new(id TEXT,topic INT,strength REAL);CREATE TABLE paper_topics_emerging(id TEXT,etopic INT);""")
    rows = [("a", "2023-01-05", 2023, 1, 0), ("b", "2023-01-09", 2023, 1, 1), ("c", "2023-01-20", 2023, 1, -1),
            ("d", "2023-02-02", 2023, 2, 0), ("e", "2023-03-15", 2023, 3, 1), ("f", "2023-03-20", 2023, 3, -1)]
    for i, cr, y, m, t in rows:
        c.execute("INSERT INTO papers_new VALUES (?,?,?,?,?,?,?)", (i, "t", "x" * 60, "cs.LG", cr, y, m))
        c.execute("INSERT INTO paper_topics_new VALUES (?,?,?)", (i, t, 0.5))
    c.execute("INSERT INTO paper_topics_emerging VALUES ('c', 3)")
    c.execute("INSERT INTO paper_topics_emerging VALUES ('f', -1)")
    c.commit()
    c.close()
    return p


def existing_csv():
    idx = pd.to_datetime(["2022-12-01", "2023-01-01", "2023-02-01"])
    return pd.DataFrame({"-1": [5, 1, 0], "0": [2, 1, 1], "1": [3, 1, 0], "TOTAL": [10, 3, 1]}, index=idx, dtype=float)


class T(unittest.TestCase):
    def test_last_complete_month(self):
        self.assertEqual(S.last_complete_month(make_db()), pd.Timestamp("2023-02-01"))

    def test_build_and_verify(self):
        db = make_db()
        r = S.build_topic_series(db, pd.Timestamp("2023-02-01"))
        self.assertEqual(r.loc["2023-01-01", ["-1", "0", "1", "TOTAL"]].tolist(), [1, 1, 1, 3])
        sample, n = S.verify_against_csv(existing_csv(), r)
        self.assertEqual(n, 0)

    def test_verify_detects_difference(self):
        r = S.build_topic_series(make_db(), pd.Timestamp("2023-02-01"))
        bad = existing_csv()
        bad.loc["2023-01-01", "0"] = 9
        sample, n = S.verify_against_csv(bad, r)
        self.assertGreaterEqual(n, 1)
        self.assertEqual(sample[0][:2], ("2023-01", "0"))

    def test_extend_adds_month_and_keeps_history(self):
        r = S.build_topic_series(make_db(), pd.Timestamp("2023-03-01"))
        out = S.extend_series(existing_csv(), r)
        self.assertEqual(str(out.index.max())[:7], "2023-03")
        self.assertEqual(out.loc["2022-12-01"].tolist(), existing_csv().loc["2022-12-01"].tolist())
        self.assertEqual(out.loc["2023-03-01", "TOTAL"], 2)
        self.assertEqual(out.loc["2023-03-01", ["-1", "1"]].tolist(), [1, 1])

    def test_unknown_topic_rejected(self):
        db = make_db()
        c = sqlite3.connect(db)
        c.execute("INSERT INTO papers_new VALUES ('z','t','x','cs.LG','2023-02-10',2023,2)")
        c.execute("INSERT INTO paper_topics_new VALUES ('z',999,0.1)")
        c.commit()
        c.close()
        with self.assertRaises(ValueError):
            S.extend_series(existing_csv(), S.build_topic_series(db, pd.Timestamp("2023-02-01")))

    def test_emerging_excludes_noise(self):
        e = S.build_emerging_series(make_db(), pd.Timestamp("2023-03-01"))
        self.assertEqual(e["3"].tolist(), [1, 0, 0])
        self.assertNotIn("-1", e.columns)


if __name__ == "__main__":
    unittest.main()
