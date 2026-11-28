import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "data-pipeline", "storage"))
import sqlite_store as S


def rec(i, **kw):
    d = {"id": i, "title": "t", "abstract": "x" * 60, "categories": "cs.LG", "created": "2026-11-03", "year": 2026, "month": 11}
    d.update(kw)
    return d


def counts(path):
    c = sqlite3.connect(path)
    r = [c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("papers_new", "paper_topics_new", "paper_topics_emerging")]
    c.close()
    return r


class Tests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.db = os.path.join(self.d, "arxiv_new.db")
        c = sqlite3.connect(self.db)
        for ddl in S.SCHEMA:
            c.execute(ddl)
        c.execute("INSERT INTO papers_new VALUES ('old1','t','a','cs.LG','2026-10-30',2026,10)")
        c.commit()
        c.close()

    def test_append_and_idempotent(self):
        recs = [rec("n1"), rec("n2"), rec("old1")]
        args = ([5, -1, 5], [0.9, 0.0, 0.5], [1], [101])
        self.assertEqual(S.append_batch(self.db, recs, *args), 2)
        self.assertEqual(counts(self.db), [3, 2, 1])
        c = sqlite3.connect(self.db)
        self.assertEqual(c.execute("SELECT etopic FROM paper_topics_emerging WHERE id='n2'").fetchone()[0], 101)
        c.close()
        self.assertEqual(S.append_batch(self.db, recs, *args), 0)      # ulang: tidak ada duplikat
        self.assertEqual(counts(self.db), [3, 2, 1])

    def test_rollback_on_failure(self):
        bad = [rec("a1"), {"id": "a2"}]                                 # record kedua rusak
        with self.assertRaises(KeyError):
            S.append_batch(self.db, bad, [1, 2], [0.1, 0.2], [], [])
        self.assertEqual(counts(self.db), [1, 0, 0])                    # tidak ada yang tersisa
        with self.assertRaises(ValueError):
            S.append_batch(self.db, [rec("z")], [1, 2], [0.1], [], [])

    def test_backup_and_existing(self):
        b = S.backup_db(self.db, os.path.join(self.d, "bk"))
        self.assertTrue(os.path.exists(b))
        self.assertEqual(counts(b)[0], 1)
        self.assertEqual(S.existing_ids(self.db, ["old1", "nope"]), {"old1"})


if __name__ == "__main__":
    unittest.main()
