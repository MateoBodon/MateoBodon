"""Checks for counts.py. Run python3 test_counts.py in this directory."""

from itertools import combinations, combinations_with_replacement
from math import comb
import unittest

from counts import YEARS, TERMS, observations, changes, rows, compare, count_law, distinct_law, tail, chart_data


def enumerate_counts(pool, m):
    """Give every position its own label, even when changes have the same value."""
    n = len(pool) - m
    counts = [[0] * (n + 1) for _ in range(m)]
    for indices in combinations(range(len(pool)), m):
        old = sorted((pool[i] for i in indices), reverse=True)
        later = [v for i, v in enumerate(pool) if i not in indices]
        for j, threshold in enumerate(old):
            counts[j][sum(v > threshold for v in later)] += 1
    return counts


class AssignmentTests(unittest.TestCase):
    def test_exact_counts_and_support(self):
        for size in range(2, 9):
            for pool in combinations_with_replacement((-1, 0, 1), size):
                for m in range(1, size):
                    for k, expected in enumerate(enumerate_counts(pool, m), 1):
                        weights = count_law(pool, m, k)
                        self.assertEqual(weights, expected, (pool, m, k))
                        for x in range(1, size - m + 1):
                            self.assertEqual(weights[x] > 0, pool[-x] > pool[-x - k])

    def test_distinct(self):
        for m in range(1, 7):
            for n in range(1, 6):
                pool = list(range(m + n))
                for k, expected in enumerate(enumerate_counts(pool, m), 1):
                    self.assertEqual(count_law(pool, m, k), expected)
                    self.assertEqual(distinct_law(m, n, k), expected)
                    self.assertEqual(sum(expected), comb(m + n, m))


class TreasuryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = observations()
        cls.sample = changes(cls.data)

    def test_full_comparison(self):
        self.assertEqual(len(self.data), 998)
        for boundary in (False, True):
            panel = changes(self.data, boundary)
            result = list(rows(panel))
            self.assertEqual(len(result), 2 * (len(YEARS) - 1) * len(TERMS))
            third, second = result[::2], result[1::2]
            self.assertEqual(sum(len(r[3]) for r in third), 8988 if boundary else 8952)
            for cohort, rank, n, dates in ((third, 3, 55, 33), (second, 2, 38, 26)):
                self.assertTrue(all(r[5] == rank for r in cohort))
                strict = [d for r in cohort for d in r[7]]
                self.assertEqual((len(strict), len(set(strict))), (n, dates))
            if not boundary:
                including_equal = [d for r in third for d in r[7] + r[8]]
                self.assertEqual((len(including_equal), len(set(including_equal))), (68, 41))
                self.assertEqual(sum(a[6] != b[6] for a, b in zip(third, second)), 26)
                self.assertEqual(sum(len(a[7]) != len(b[7]) for a, b in zip(third, second)), 12)

    def test_ten_year(self):
        old, new = self.sample[2023]["10Y"], self.sample[2024]["10Y"]
        for k in (2, 3):
            self.assertEqual(compare(old, new, k),
                             (15, ["2024-02-02", "2024-04-10", "2024-11-06"], ["2024-06-07"]))

    def test_seven_year(self):
        old, new = self.sample[2023]["7Y"], self.sample[2024]["7Y"]
        cutoff, above, equal = compare(old, new, 3)
        self.assertEqual((cutoff, len(above), len(equal)), (16, 5, 0))
        self.assertEqual(compare(old, new, 2),
                         (17, ["2024-02-02", "2024-04-10"],
                          ["2024-02-13", "2024-06-07", "2024-10-04"]))
        weights = count_law([v for v, _ in old + new], len(old), 3)
        self.assertEqual(weights[3:5], [0, 0])
        self.assertEqual(tail(weights, 3), tail(weights, 5))
        self.assertAlmostEqual(float(tail(weights, 3)), 0.2249019348, places=9)
        self.assertEqual(2 * tail(distinct_law(len(old), len(new), 3), 3), 1)

    def test_chart_keeps_all_relevant_dates(self):
        chart = chart_data(self.sample)
        for year, term, old, new, _, k, threshold, above, equal in rows(self.sample):
            entry = chart[f"{term}-{year}"]
            self.assertEqual(compare(entry["earlier"], entry["later"], k), (threshold, above, equal))
            self.assertEqual([v for v, count in entry["groups"] for _ in range(count)],
                             sorted([v for v, _ in old + new], reverse=True))


if __name__ == "__main__":
    unittest.main()
