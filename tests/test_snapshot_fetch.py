import datetime as dt
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data-pipeline", "ingestion")
sys.path.insert(0, ROOT)
import arxiv_fetch as F  # noqa: E402
import snapshot_fetch as S  # noqa: E402

LONG = "word " * 20


def line(i, cats, created="Tue, 3 Nov 2026 17:59:59 GMT", abstract=LONG, versions=True):
    r = {"id": i, "title": "A  title\n here", "abstract": abstract, "categories": cats, "update_date": "2026-11-20"}
    if versions:
        r["versions"] = [{"version": "v1", "created": created}, {"version": "v2", "created": "Fri, 20 Nov 2026 10:00:00 GMT"}]
    return json.dumps(r)


class T(unittest.TestCase):
    def snapshot(self, lines):
        p = os.path.join(tempfile.mkdtemp(), "snap.json")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        return p

    def test_filters_and_dates(self):
        p = self.snapshot([
            line("2611.00001", "cs.LG stat.ML"),
            line("2611.00002", "math.CO"),                                   # bukan kategori AI
            line("2611.00003", "cs.AI", created="Mon, 1 Jun 2026 00:00:00 GMT"),   # di luar rentang tanggal
            line("2611.00004", "cs.CV", abstract="short"),                   # abstrak terlalu pendek
            line("2611.00001", "cs.LG"),                                     # duplikat
            line("2611.00005", "cs.CL", versions=False),                     # tanpa riwayat versi
            "bukan json {{",                                                 # baris rusak diabaikan
            line("2611.00006", "cs.AI"),
        ])
        out = S.fetch_from_snapshot(p, dt.datetime(2026, 11, 1), dt.datetime(2026, 11, 30))
        self.assertEqual([r["id"] for r in out], ["2611.00001", "2611.00006"])
        r = out[0]
        self.assertEqual((r["created"], r["year"], r["month"], r["title"], r["categories"]), ("2026-11-03", 2026, 11, "A title here", "cs.LG stat.ML"))

    def test_uses_first_version_date(self):
        p = self.snapshot([line("2611.00007", "cs.LG", created="Thu, 29 Oct 2026 23:00:00 GMT")])
        out = S.fetch_from_snapshot(p, dt.datetime(2026, 10, 1), dt.datetime(2026, 10, 31, 23, 59))
        self.assertEqual((out[0]["created"], out[0]["month"]), ("2026-10-29", 10))   # v1, bukan v2 (20 Nov)

    def test_403_message(self):
        class R:
            status_code, headers, text = 403, {}, ""

        class Sess:
            headers = {}

            def get(self, *a, **k):
                return R()
        with self.assertRaises(F.ArxivError) as cm:
            F.make_http_get(Sess(), retries=3, sleep=lambda s: None)({})
        self.assertIn("403", str(cm.exception))
        self.assertIn("--snapshot", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
