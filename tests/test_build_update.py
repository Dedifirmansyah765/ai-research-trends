import copy
import datetime as dt
import os
import sys
import unittest

import pandas as pd

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "data-pipeline", "publish"))
import build_update as B


# Hitungan manual: TOTAL per bulan = 8 (2022-12), 4, 3, 4 (2023-01..03) -> 2022 = 8, 2023 = 11, semua = 19.
# Noise ('-1') 2023 = 2+2+2 = 6 -> 6/11.
def inputs():
    idx = pd.to_datetime(["2022-12-01", "2023-01-01", "2023-02-01", "2023-03-01"])
    ts = pd.DataFrame({"-1": [4, 2, 2, 2], "0": [3, 2, 0, 1], "1": [1, 0, 1, 1]}, index=idx, dtype=float)
    ts["TOTAL"] = ts.sum(axis=1)
    es = pd.DataFrame({"3": [0, 1, 0, 2]}, index=idx, dtype=float)
    existing = {"t0": {"label": "RL", "keywords": ["rl"]}, "e3": {"label": "agents", "keywords": ["agent"]}}
    mom = {"method": {"k": 1}, "topics": {"t0": {"direction": "increasing", "share_change_pp": 0.12345}}}
    return ts, es, existing, mom


class T(unittest.TestCase):
    def build(self):
        ts, es, ex, mom = inputs()
        return B.build_update(ts, es, ex, mom, {"2023": {"total": 1}}, {"dataset_version": "v1", "total_topics": 2},
                              pd.Timestamp("2023-03-01"), today=dt.date(2026, 12, 1))

    def test_values(self):
        u = self.build()
        self.assertEqual(u["yearly_stats"]["2022"], {"ai_articles": 8, "partial": False})
        self.assertEqual(u["yearly_stats"]["2023"]["ai_articles"], 11)
        self.assertTrue(u["yearly_stats"]["2023"]["partial"])
        t0 = u["topic_index"]["t0"]
        self.assertEqual((t0["label"], t0["total"], t0["first_year"], t0["last_year"], t0["momentum"]), ("RL", 6, 2022, 2023, "increasing"))
        self.assertEqual(len(t0["spark"]), 12)
        self.assertEqual(t0["spark"][-2:], [3, 3])
        self.assertEqual(u["topic_index"]["e3"]["total"], 3)
        self.assertEqual(u["topic_index"]["t1"]["momentum"], "unknown")
        md = u["metadata"]
        self.assertEqual((md["coverage_end"], md["total_ai_articles"], md["last_updated"], md["dataset_version"], md["total_topics"]),
                         ("2023-03", 19, "2026-12-01", "v1", 2))
        self.assertEqual(md["noise_share_latest_year"], round(6 / 11, 3))

    def test_compare_identical_then_changed(self):
        u = self.build()
        live = {"metadata": copy.deepcopy(u["metadata"]), "yearly_stats": copy.deepcopy(u["yearly_stats"]),
                "topic_index": copy.deepcopy(u["topic_index"])}
        self.assertEqual(B.compare_public(u, live), [])
        live["topic_index"]["t0"]["total"] = 99
        live["yearly_stats"]["2023"]["ai_articles"] = 1
        paths = [d[0] for d in B.compare_public(u, live)]
        self.assertIn("topic_index/t0/total", paths)
        self.assertIn("yearly_stats/2023/ai_articles", paths)

    def test_missing_topic_reported(self):
        u = self.build()
        live = {"metadata": u["metadata"], "yearly_stats": u["yearly_stats"], "topic_index": {}}
        self.assertTrue(any(d[0].startswith("topic_index/") for d in B.compare_public(u, live)))


if __name__ == "__main__":
    unittest.main()
