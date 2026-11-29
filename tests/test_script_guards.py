"""Penjaga agar perbaikan penting pada skrip analisis tidak hilang tanpa disadari (mis. tertimpa zip lama)."""
import os
import unittest

ANA = os.path.join(os.path.dirname(__file__), "..", "data-pipeline", "analysis")


def read(name):
    with open(os.path.join(ANA, name), encoding="utf-8") as f:
        return f.read()


class Guards(unittest.TestCase):
    def test_category_script_applies_abstract_filter(self):
        s = read("export_category_stats.py")
        self.assertEqual(s.count("length(p.abstract) > 50"), 2, "filter abstrak > 50 karakter hilang pada data lama")
        self.assertIn("length(abstract) > 50", s, "filter abstrak > 50 karakter hilang pada data baru")

    def test_momentum_script_uses_parametrized_cutoff(self):
        s = read("export_momentum_all.py")
        self.assertIn("p.year * 12 + p.month <= ?", s)
        self.assertNotIn("p.month >= 11", s)


if __name__ == "__main__":
    unittest.main()
