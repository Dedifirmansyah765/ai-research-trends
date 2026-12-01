import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "data-pipeline")
sys.path.insert(0, os.path.join(ROOT, "publish"))
import publish_topic_examples as P  # noqa: E402


def make_db():
    d = tempfile.mkdtemp()
    c = sqlite3.connect(os.path.join(d, "arxiv_new.db"))
    c.executescript("""CREATE TABLE papers_new(id TEXT PRIMARY KEY,title TEXT,abstract TEXT,categories TEXT,created TEXT,year INT,month INT);
    CREATE TABLE paper_topics_new(id TEXT,topic INT,strength REAL);CREATE TABLE paper_topics_emerging(id TEXT,etopic INT);""")
    arts = [("2301.00001", "Title  one\nwrapped", "2023-01-05", 2023, 1, 0, 0.9), ("2301.00002", "Two", "2023-02-05", 2023, 2, 0, 0.5),
            ("2301.00003", "Three", "2023-03-05", 2023, 3, 0, 0.7), ("2301.00004", "Four", "2023-04-05", 2023, 4, 0, 0.1),
            ("2611.00009", "Nov partial", "2026-11-20", 2026, 11, 0, 1.0), ("2301.00005", "Noise", "2023-05-05", 2023, 5, -1, 0.99),
            ("2401.00001", "E-old", "2024-01-02", 2024, 1, None, None), ("2501.00001", "E-mid", "2025-01-02", 2025, 1, None, None),
            ("2601.00001", "E-new", "2026-01-02", 2026, 1, None, None), ("2602.00001", "E-newest", "2026-02-02", 2026, 2, None, None),
            ("2611.00010", "E-nov", "2026-11-25", 2026, 11, None, None)]
    for i, t, cr, y, m, topic, s in arts:
        c.execute("INSERT INTO papers_new VALUES (?,?,?,?,?,?,?)", (i, t, "x" * 60, "cs.LG", cr, y, m))
        if topic is not None:
            c.execute("INSERT INTO paper_topics_new VALUES (?,?,?)", (i, topic, s))
        else:
            c.execute("INSERT INTO paper_topics_emerging VALUES (?,?)", (i, 3))
    c.execute("INSERT INTO paper_topics_emerging VALUES ('2301.00005', -1)")
    c.commit()
    c.close()
    return d


class T(unittest.TestCase):
    def run_export(self):
        d = make_db()
        out = os.path.join(d, "o.json")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "analysis", "export_topic_examples.py"), "--source", d,
                            "--last", "2026-10-01", "--out", out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.load(open(out, encoding="utf-8"))

    def test_first_model_top_strength_and_cutoff(self):
        data = self.run_export()
        self.assertEqual([e["id"] for e in data["t0"]], ["2301.00001", "2301.00003", "2301.00002"])
        self.assertNotIn("2611.00009", [e["id"] for e in data["t0"]])      # bulan belum lengkap dikeluarkan
        self.assertNotIn("t-1", data)                                       # noise tidak punya contoh
        self.assertEqual(data["t0"][0]["title"], "Title one wrapped")      # spasi dan baris baru dirapikan

    def test_emerging_most_recent(self):
        data = self.run_export()
        self.assertEqual([e["id"] for e in data["e3"]], ["2602.00001", "2601.00001", "2501.00001"])
        self.assertNotIn("e-1", data)

    def test_validate(self):
        ok = {"t0": [{"id": "2301.00001", "title": "T", "created": "2023-01-05"}], "e3": [{"id": "2602.12345", "title": "T", "created": "x"}]}
        self.assertEqual(P.validate_examples(ok), [])
        self.assertTrue(P.validate_examples({}))
        self.assertTrue(P.validate_examples({"x1": ok["t0"]}))
        self.assertTrue(P.validate_examples({"t0": [{"id": "bad", "title": "T"}]}))
        self.assertTrue(P.validate_examples({"t0": [{"id": "2301.00001", "title": " "}]}))
        self.assertTrue(P.validate_examples({"t0": []}))


if __name__ == "__main__":
    unittest.main()
