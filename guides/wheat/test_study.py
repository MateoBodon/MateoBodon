"""Offline invariants and independent tabulations of the published extracts."""

import csv
from fractions import Fraction
from pathlib import Path
import unittest

import figure
import measure


def rows(name):
    with (Path(__file__).parent / "data" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class DroughtStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = rows("cells.csv")
        cls.cells = {r["county"]: r for r in cls.data}
        cls.maps = measure.compute()

    def test_dated_signal(self):
        for r, published, expected in zip(
            self.maps, ["2026-03-26", "2026-04-02"], [29.1309375, 31.0115625], strict=True
        ):
            self.assertEqual(r["release"], published)
            self.assertAlmostEqual(r["fsa"][2025]["team"], expected)
            self.assertLess(expected, 35)
            self.assertGreater(r["fsa"][2025]["area"], 35)

    def test_acreage_labels(self):
        # "West" subdivisions do not disappear when aggregating to Census counties.
        m = {r["fsa"]: r["county"] for r in rows("weights.csv") if r["fsa"] != r["county"]}
        self.assertEqual(
            m, {"27112": "27111", "27120": "27119", "27138": "27137", "46113": "46102"}
        )
        a, b = self.maps[0]["fsa"].values()
        self.assertAlmostEqual(a["lost"], 224748.66)
        self.assertAlmostEqual(b["lost"], 223231.065)
        self.assertLess(a["rounding"][1], 35)
        self.assertGreater(b["rounding"][0], 35)
        self.assertGreater(a["join"], 35)

    def test_accounting(self):
        first, second = self.maps
        self.assertEqual(
            [first["mapped"]["tagged"], second["mapped"]["tagged"]], [22656799, 22661788]
        )
        for r in self.maps:
            for f in ("wheat", "tagged"):
                self.assertEqual(r["spring"][f], r["spring_only"][f] + r["durum"][f])
                self.assertEqual(r["mapped"][f], r["spring"][f] + r["winter"][f])
            self.assertEqual(r["mapped"]["wheat"], 61396848)
            self.assertEqual(r["combined"]["wheat"], 61396848 + 33367)
            self.assertEqual(r["mapped"]["detail"]["38"]["tagged"], 0)
        joint = measure.change(self.cells)["total"]
        self.assertEqual((joint["entered"], joint["left"]), (618400, 613411))
        self.assertEqual(sum(joint.values()), 61396848)
        self.assertEqual(joint["both"] + joint["left"], first["mapped"]["tagged"])
        self.assertEqual(joint["both"] + joint["entered"], second["mapped"]["tagged"])

    def test_reweight_one_county_at_a_time(self):
        for r in self.maps:
            prefix = r["conditions"] + "_"
            pooled = boundary = 0
            gap = Fraction()
            for row in self.data:
                w, s = int(row["winter"]), int(row["spring"]) + int(row["durum"])
                if not (w and s):
                    continue
                winter = Fraction(int(row[prefix + "winter"]), w)
                other = Fraction(int(row[prefix + "spring"]) + int(row[prefix + "durum"]), s)
                gap += (w + s) * (winter - other)
                pooled += w + s
                if 0 < int(row[prefix + "cells"]) < int(row["cells"]):
                    boundary += w + s
                else:
                    self.assertEqual(winter, other)
            v = r["comparison"]
            self.assertEqual(pooled, 61376684)
            self.assertEqual(v["county"]["groups"], 249)
            self.assertEqual(sum(v["boundary"]["cells"]), boundary)
            self.assertAlmostEqual(
                v["county"]["pooled"]["gap"], float(100 * gap / pooled), places=11
            )
            self.assertAlmostEqual(
                v["boundary"]["pooled"]["gap"], float(100 * gap / boundary), places=11
            )

    def test_scarce_cells(self):
        v = self.maps[0]["comparison"]
        self.assertEqual(v["minimum"][1000]["groups"], 160)
        self.assertAlmostEqual(v["minimum"][1000]["pooled"]["gap"], 0.720610336)
        self.assertGreater(v["minimum"][10000]["pooled"]["gap"], 1)
        with self.assertRaises(ValueError):
            measure.standardize(self.cells, measure.DAYS[0], minimum=2000000)

    def test_bounds(self):
        broken = {**self.cells, "30091": {**self.cells["30091"], "20260324_winter": "724"}}
        with self.assertRaises(ValueError):
            measure.mapped(broken, measure.DAYS[0], ("winter",))
        with self.assertRaises(ValueError):
            measure.mean({"27112": 1}, {"27111": 100})

    def test_map_totals(self):
        tiles = rows("tiles.csv")
        self.assertEqual(len(tiles), len({(t["row"], t["col"]) for t in tiles}))
        for r in self.maps:
            for layer, group in [("spring_durum", "spring"), ("winter", "winter")]:
                field = r["conditions"] + "_" + layer
                self.assertTrue(all(0 <= int(t[field]) <= int(t[layer]) for t in tiles))
                self.assertEqual(sum(int(t[layer]) for t in tiles), r[group]["wheat"])
                self.assertEqual(sum(int(t[field]) for t in tiles), r[group]["tagged"])
        figure.verify()


if __name__ == "__main__":
    unittest.main()
