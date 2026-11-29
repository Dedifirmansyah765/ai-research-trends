import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "data-pipeline", "ingestion"))
import arxiv_fetch as A

LONG = "word " * 20


def entry(i, cats=("cs.LG",), abstract=LONG, pub="2026-11-03T17:59:59Z", ver="v2"):
    cs = "".join(f'<category term="{c}"/>' for c in cats)
    return (f"<entry><id>http://arxiv.org/abs/{i}{ver}</id><published>{pub}</published>"
            f"<title>  A  title\n here </title><summary>{abstract}</summary>{cs}</entry>")


def feed(entries, total):
    return ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">'
            f"<opensearch:totalResults>{total}</opensearch:totalResults>{''.join(entries)}</feed>")


class Fake:
    def __init__(self, codes):
        self.codes, self.headers, self.calls = list(codes), {}, 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        code = self.codes.pop(0)
        return type("R", (), {"status_code": code, "text": feed([entry("2611.00001")], 1)})()


class T(unittest.TestCase):
    def test_parse(self):
        total, r = A.parse_feed(feed([entry("2611.01234", ("cs.LG", "stat.ML"), "a\n b   c")], 1))
        self.assertEqual(total, 1)
        self.assertEqual(r[0]["id"], "2611.01234")
        self.assertEqual((r[0]["title"], r[0]["abstract"], r[0]["categories"]), ("A title here", "a b c", "cs.LG stat.ML"))
        self.assertEqual((r[0]["created"], r[0]["year"], r[0]["month"]), ("2026-11-03", 2026, 11))

    def test_clean(self):
        recs = [A.parse_feed(feed([entry(i, c, a)], 1))[1][0] for i, c, a in
                [("1", ("cs.LG",), LONG), ("1", ("cs.LG",), LONG), ("2", ("math.CO",), LONG),
                 ("3", ("cs.AI",), "short"), ("4", ("cs.AI",), "x" * 50), ("5", ("cs.CV",), "x" * 51)]]
        self.assertEqual([r["id"] for r in A.clean_records(recs)], ["1", "5"])

    def test_pagination_and_rate(self):
        pages = [feed([entry("a1"), entry("a2")], 3), feed([entry("a3")], 3)]
        seen, sleeps = [], []
        lim = A.RateLimiter(3.0, sleep=sleeps.append, clock=lambda: 0.0)

        def get(p):
            seen.append(p["start"])
            return pages.pop(0)
        res = A.fetch_window(dt.datetime(2026, 11, 1), dt.datetime(2026, 11, 8), get, lim, page=2)
        self.assertEqual([r["id"] for r in res], ["a1", "a2", "a3"])
        self.assertEqual(seen, [0, 2])
        self.assertEqual(sleeps, [3.0])

    def test_too_large_and_incomplete(self):
        lim = A.RateLimiter(0, sleep=lambda s: None)
        with self.assertRaises(A.WindowTooLarge):
            A.fetch_window(dt.datetime(2026, 1, 1), dt.datetime(2026, 1, 8), lambda p: feed([], 30001), lim)
        with self.assertRaises(A.ArxivError):
            A.fetch_window(dt.datetime(2026, 1, 1), dt.datetime(2026, 1, 8), lambda p: feed([entry("x")], 5), lim)

    def test_error_entry(self):
        err = '<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/api/errors#x</id><summary>bad</summary></entry></feed>'
        with self.assertRaises(A.ArxivError):
            A.parse_feed(err)

    def test_retry(self):
        s = Fake([503, 429, 200])
        waits = []
        out = A.make_http_get(s, retries=5, sleep=waits.append)({"x": 1})
        self.assertIn("2611.00001", out)
        self.assertEqual((s.calls, waits), (3, [10, 20]))
        with self.assertRaises(A.ArxivError):
            A.make_http_get(Fake([503] * 3), retries=3, sleep=lambda s: None)({})
        with self.assertRaises(A.ArxivError):
            A.make_http_get(Fake([404]), retries=3, sleep=lambda s: None)({})

    def test_windows_query_and_known(self):
        w = list(A.iter_windows(dt.datetime(2026, 11, 1), dt.datetime(2026, 11, 11), 7))
        self.assertEqual(len(w), 2)
        self.assertEqual(w[1][1], dt.datetime(2026, 11, 11))
        q = A.build_query(*w[0])
        self.assertIn("submittedDate:[202611010000 TO 202611080000]", q)
        self.assertIn("cat:stat.ML", q)
        lim = A.RateLimiter(0, sleep=lambda s: None)
        out = A.fetch_new(dt.datetime(2026, 11, 1), dt.datetime(2026, 11, 5), lambda p: feed([entry("k1"), entry("n1")], 2), lim, known_ids={"k1"})
        self.assertEqual([r["id"] for r in out], ["n1"])




class T2(unittest.TestCase):
    def test_retry_after_header_and_log(self):
        class R:
            def __init__(self, code, headers=None):
                self.status_code, self.headers, self.text = code, headers or {}, feed([entry("2611.00001")], 1)

        class S:
            headers = {}

            def __init__(self):
                self.rs = [R(429, {"Retry-After": "45"}), R(429), R(200)]

            def get(self, url, params=None, timeout=None):
                return self.rs.pop(0)
        waits, msgs = [], []
        out = A.make_http_get(S(), retries=5, sleep=waits.append, log=msgs.append)({})
        self.assertIn("2611.00001", out)
        self.assertEqual(waits, [45.0, 20])           # Retry-After dihormati bila lebih besar dari backoff
        self.assertEqual(len(msgs), 2)

    def test_cache_reuses_downloads(self):
        import tempfile
        d = tempfile.mkdtemp()
        lim = A.RateLimiter(0, sleep=lambda s: None)
        calls = []

        def get(p):
            calls.append(p["start"])
            return feed([entry("c1"), entry("c2")], 2)
        w = (dt.datetime(2026, 11, 1), dt.datetime(2026, 11, 8))
        r1 = A.fetch_window(*w, get, lim, page=2, cache_dir=d)

        def boom(p):
            raise AssertionError("tidak boleh mengunduh lagi")
        r2 = A.fetch_window(*w, boom, lim, page=2, cache_dir=d)
        self.assertEqual([r["id"] for r in r1], [r["id"] for r in r2])
        self.assertEqual(calls, [0])


if __name__ == "__main__":
    unittest.main()
