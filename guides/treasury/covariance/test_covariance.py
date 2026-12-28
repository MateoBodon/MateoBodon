"""Offline tests on the Treasury file. Standard library only."""

import io
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

import groups
from bounds import MATURITIES, measures, proposals, rates
from sensitivity import variants
from witnesses import CONTRASTS, contrast, full_span, smallest_failure

HERE = Path(__file__).resolve().parent


class CovarianceTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(sum(map(len, rates().values())), 998)
        specifications = [
            ([248, 249, 249, 248], 25, 2),
            ([248, 250, 250, 249], 25, 2),
            ([248, 248, 249, 248], 25, 1),
            ([51, 51, 52, 52], 28, 3),
            ([50, 51, 51, 50], 29, 4),
        ]
        for (name, data), (n, bad, missed) in zip(variants(), specifications, strict=True):
            with self.subTest(sampling=name):
                self.assertEqual([len(x) for x in data.values()], n)
                counts = Counter(r["verdict"] for r, _ in proposals(data))
                self.assertEqual(counts, {"pair": bad - missed, "joint": missed, "pass": 36 - bad})

    def test_exact_bounds(self):
        expected = {
            (False, 2023, "1M"): (3, 6, 55),
            (False, 2023, "2M"): (4, 7, 165),
            (True, 2024, "1M"): (8, 3, 330),
            (True, 2024, "2M"): (5, 2, 330),
            (True, 2024, "3M"): (3, 2, 55),
        }
        found = {}
        for weekly in [False, True]:
            incr = 0
            for case, matrix in measures(weekly=weekly):
                term = case["tenor"]
                if case["target"] > case["base"]:
                    incr += 1
                    self.assertEqual(case["verdict"], "pass")
                if case["verdict"] == "pass":
                    continue
                self.assertTrue(full_span(case, matrix))
                if case["verdict"] == "joint":
                    size, bad, count, _ = list(smallest_failure(case, matrix))[-1]
                    found[(weekly, case["year"], term)] = (size, bad, count)
                    if not weekly:
                        weights, result = CONTRASTS[term]
                        before, after = contrast(case, matrix, weights)
                        self.assertGreater(before, 0)
                        self.assertEqual(after, result)
            self.assertEqual(incr, 7)
        self.assertEqual(found, expected)

    def test_contrast_from_changes(self):
        # Compute the two-month result directly as a sample variance and an adjustment.
        original = dict(variants())["Original daily"]

        def variance(x):
            n = len(x)
            return Fraction(n * sum(v * v for v in x) - sum(x) ** 2, n * (n - 1))

        column = MATURITIES.index("2M")

        def var_two(year):
            return variance([r[column] for r in original[year]])

        w = [CONTRASTS["2M"][0].get(term, 0) for term in MATURITIES]
        v = variance([sum(x * z for x, z in zip(row, w, strict=True)) for row in original[2023]])
        self.assertEqual(v, Fraction(55971930, 61752))
        self.assertEqual(v + 49 * (var_two(2024) - var_two(2023)), Fraction(-89369, 30876))

    def test_figure_source(self):
        output = io.StringIO()
        groups.table(output)
        self.assertEqual(output.getvalue(), (HERE / "groups.csv").read_text(encoding="utf-8"))
        self.assertEqual(
            groups.chart("2M") + "\n", (HERE / "two-month.svg").read_text(encoding="utf-8")
        )


if __name__ == "__main__":
    unittest.main()
