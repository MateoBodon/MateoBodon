"""Checks for the portable reader. They do not need imagery or network access."""

import hashlib
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np

import check_tables
import verify_source


class Record(unittest.TestCase):
    def test_inventory(self):
        files = verify_source.check()
        self.assertIn("reference/decision.json", files)
        self.assertEqual(len([p for p in files if p.startswith("selection/")]), 72)
        self.assertEqual(len([p for p in files if p.endswith(".npz")]), 9)

    def test_inventory_rejects_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            digest = hashlib.sha256(b"measurement").hexdigest()
            manifest = root / "SHA256SUMS"
            normal = digest + "  values.csv\n"
            manifest.write_text(normal)
            (root / "values.csv").write_bytes(b"measurement")
            self.assertEqual(verify_source.check(root), {"values.csv"})
            (root / "values.csv").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                verify_source.check(root)
            (root / "values.csv").write_bytes(b"measurement")
            for invalid in ("", normal * 2, normal.replace("values", "../values"), "garbage"):
                manifest.write_text(invalid)
                with self.assertRaises(ValueError):
                    verify_source.check(root)

    def test_aggregate(self):
        with redirect_stdout(io.StringIO()):
            decision = check_tables.analysis()
        self.assertGreater(decision["difference"], 0)
        self.assertLess(decision["bounds"][0], 0)
        self.assertEqual(decision["wins"], 5)

    def test_duplicate_and_misleading_scores(self):
        old = check_tables.read
        for corruption in ("duplicate", "delete", "gain", "renumber"):

            def read(name):
                rows = old(name)
                if name == "regional-measures.csv":
                    if corruption == "duplicate":
                        rows.append(rows[-1])
                    if corruption == "delete":
                        rows.pop()
                    if corruption == "gain":
                        for row in rows:
                            if row["estimator"] == "multi":
                                row["rmse"] = "0"
                    if corruption == "renumber":
                        rows[1]["region"] = "T99"
                return rows

            with patch.object(check_tables, "read", read), redirect_stdout(io.StringIO()):
                with self.assertRaises(AssertionError):
                    check_tables.analysis()

    def test_separate_years(self):
        pilot = check_tables.read("screen-2021/masks.csv")
        roster = check_tables.read("regions.csv")
        self.assertEqual(len(pilot), 72)
        self.assertEqual(
            [
                sum(int(r[k]) for r in pilot)
                for k in ["attempts", "mask512_nine", "mask512_lattice", "mask160_lattice"]
            ],
            [425, 23, 28, 69],
        )
        self.assertEqual(sum(int(r["windows"]) for r in roster), 246)
        self.assertEqual(sum(int(r["windows"]) > 0 for r in roster), 69)
        self.assertEqual(sum(r["scene_utc"].startswith("2020-") for r in roster), 69)
        self.assertEqual([x["region"] for x in pilot], [x["region"] for x in roster])
        self.assertEqual([x["subset"] for x in pilot], [x["split"] for x in roster])


class IndependentNetwork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sample

        cls.engine = sample

    def test_pixel_order(self):
        v = np.broadcast_to(np.arange(16)[:, None, None], (16, 40, 40))
        output = self.engine.shuffle(v)
        np.testing.assert_array_equal(output, np.tile(np.arange(16).reshape(4, 4), (40, 40)))

    def test_constant_reflectance(self):
        d, u = self.engine.operators()
        np.testing.assert_allclose(d @ np.ones((160, 160)) @ d.T, 1, atol=1e-12, rtol=0)
        np.testing.assert_allclose(u @ np.ones((40, 40)) @ u.T, 1, atol=1e-12, rtol=0)

    def test_masked_predictions_ignore_color(self):
        params = self.engine.load_model()
        y = np.random.default_rng(7).uniform(0.1, 0.35, (1, 4, 160, 160))
        a = self.engine.predict(y, *params)
        y[:, :3] *= 0.7
        b = self.engine.predict(y, *params)
        for m in ["cubic", "nir", "masked"]:
            np.testing.assert_array_equal(a[m], b[m])
        self.assertGreater(np.max(np.abs(a["multi"] - b["multi"])), 1e-6)

    def test_unavailable_site(self):
        for invalid in ["A01", "E09", "../"]:
            with self.assertRaisesRegex(SystemExit, "held-out"):
                self.engine.run(invalid)


if __name__ == "__main__":
    unittest.main()
