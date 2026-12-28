"""Match pixels by their recorded visible bands, within one field at a time.

No model or training data. The default checks saved tables without network
access. --rebuild decodes the source images and compares the result to the
saved tables. See pairs.md. Contains modified Copernicus Sentinel data 2020.
"""

import argparse
import csv
from collections import Counter
from fractions import Fraction
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
TABLE = HERE / "reference" / "pairs.csv"
SUMMARY = HERE / "reference" / "pair-summary.json"
CREDIT = "Contains modified Copernicus Sentinel data 2020"
INDEX_HASH = "78e2e461425ead1246e986e056b4ef9299c0481af3611b20d41534ad6645faa4"
SIDE = 96


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def index():
    raw = (HERE / "index.json").read_bytes()
    check(hashlib.sha256(raw).hexdigest() == INDEX_HASH, "unexpected source register")
    rows = [r for r in json.loads(raw)["regions"] if r["split"] == "test"]
    check(len(rows) == len({r["region"] for r in rows}) == 24, "expected 24 regions")
    for r in rows:
        check(r["band_order"] == ["blue", "green", "red", "nir"], "band order")
        check(r["processing"] == "02.14", "unexpected processing baseline")
        for k in r["band_order"]:
            (b,) = r["properties"][k]["raster:bands"]
            check((b["scale"], b["offset"], b["nodata"]) == (0.0001, 0, 0), "scale or offset")
    return sorted(rows, key=lambda r: r["region"])


def observations(info):
    """Re-use the independent tile reader. Verify exact integer recovery."""
    import numpy as np
    from sample import read_field

    x = read_field(info)
    check(np.isfinite(x).all() and x.min() > 0 and x.max() <= 6.5535, "invalid measurement")
    digital = np.rint(x * 10000).astype("<u2")
    check(hashlib.sha256(digital.tobytes()).hexdigest() == info["chip"], "chip hash")
    return digital[:, :, 32:128, 32:128]


def locate(i):
    return list(divmod(i, SIDE))


def one_field(field, info, number):
    # Group on original 16-bit values with no color conversion or tolerance.
    blue, green, red, nir = (band.ravel().tolist() for band in field)
    groups = {}
    for i, key in enumerate(zip(red, green, blue)):
        groups.setdefault(key, []).append(i)
    pairs = []
    loss = Fraction(0)
    misses = 0
    repeats = [v for v in groups.values() if len(v) > 1]
    for group in repeats:
        # Each repeated input must get a common estimate. Its least possible
        # squared loss is the sum of squared deviations from the group mean.
        target = [nir[i] for i in group]
        misses += len(target) - max(Counter(target).values())
        loss += sum(y * y for y in target) - Fraction(sum(target) ** 2, len(target))
        for i, j in combinations(group, 2):
            pairs.append(
                (
                    abs(nir[i] - nir[j]),
                    info["region"],
                    number,
                    i,
                    j,
                    red[i],
                    green[i],
                    blue[i],
                    nir[i],
                    nir[j],
                )
            )
    gaps = sorted(p[0] for p in pairs)
    row = dict(
        region=info["region"],
        field=number,
        pixels=len(nir),
        repeated_triples=len(repeats),
        matched_pixels=sum(map(len, repeats)),
        pairs=len(gaps),
        different=sum(v != 0 for v in gaps),
        gap_ge_100=sum(v >= 100 for v in gaps),
        median_gap_dn=median(gaps) if gaps else "",
        max_gap_dn=max(gaps, default=""),
        min_exact_misses=misses,
        min_sse_dn2=str(loss),
    )
    return row, pairs


def example(record):
    gap, site, field, i, j, r, g, b, a, z = record
    return dict(
        region=site,
        field=field,
        rgb=[r, g, b],
        pixel_a=locate(i),
        pixel_b=locate(j),
        nir_a=a,
        nir_b=z,
        gap_dn=gap,
    )


def totals(rows):
    sums = {
        k: sum(int(r[k]) for r in rows)
        for k in (
            "pixels",
            "matched_pixels",
            "repeated_triples",
            "pairs",
            "different",
            "gap_ge_100",
            "min_exact_misses",
        )
    }
    loss = sum(Fraction(r["min_sse_dn2"]) for r in rows)
    sums["min_rmse"] = round(math.sqrt(loss / sums["pixels"]) / 10000, 10)
    sites = sorted({r["region"] for r in rows})
    ratios = []
    for site in sites:
        same = [row for row in rows if row["region"] == site]
        n = sum(int(r["pairs"]) for r in same)
        if n:
            ratios.append(sum(int(r["different"]) for r in same) / n)
    sums["mean_region_fraction_different"] = round(sum(ratios) / len(ratios), 10)
    return sums


def rebuild(regions):
    rows, pairs = [], []
    for info in regions:
        for n, field in enumerate(observations(info), 1):
            row, results = one_field(field, info, n)
            rows.append(row)
            pairs += results
    pairs.sort()
    gaps = [p[0] for p in pairs]
    out = dict(
        attribution=CREDIT,
        regions=len(regions),
        fields=len(rows),
        **totals(rows),
        median_gap_dn=median(gaps),
        examples={
            "upper_middle": example(pairs[len(pairs) // 2]),
            "largest": example(pairs[-1]),
            "equal": example(pairs[0]),
        },
    )
    return rows, out


def verify(rows, summary, regions):
    expected = [(r["region"], n) for r in regions for n in range(1, len(r["windows"]) + 1)]
    check([(r["region"], int(r["field"])) for r in rows] == expected, "incorrect field list")
    for row in rows:
        n, m, g, p, d, h, misses = (
            int(row[k])
            for k in (
                "pixels",
                "matched_pixels",
                "repeated_triples",
                "pairs",
                "different",
                "gap_ge_100",
                "min_exact_misses",
            )
        )
        check(
            n == SIDE**2 and 2 * g <= m <= n and g <= p and 0 <= h <= d <= p, "invalid field counts"
        )
        check(0 <= misses <= m - g and Fraction(row["min_sse_dn2"]) >= 0, "impossible field loss")
    check(summary["fields"] == len(rows) and summary["regions"] == len(regions), "sample")
    for k, x in totals(rows).items():
        check(x == summary[k], f"mismatch for {k}")
    for ex in summary["examples"].values():
        check(abs(ex["nir_a"] - ex["nir_b"]) == ex["gap_dn"], "incorrect pixel difference")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rebuild", action="store_true", help="also compare with all source pixels"
    )
    opts = parser.parse_args()
    regions = index()
    with TABLE.open(newline="", encoding="utf8") as f:
        saved = list(csv.DictReader(f))
    summary = json.loads(SUMMARY.read_text())
    verify(saved, summary, regions)
    if opts.rebuild:
        rows, out = rebuild(regions)
        check([{k: str(v) for k, v in r.items()} for r in rows] == saved, "field results differ")
        check(out == summary, "summary or selected observations differ")
        print("Matched every field and example against the satellite files.")
    else:
        print("Checked saved field counts and totals only. Use --rebuild to check the imagery.")
    print(f'{summary["pixels"]:,} pixels in {summary["fields"]} windows')
    print(f'{summary["pairs"]:,} equal-RGB pairs, {summary["different"]:,} different in infrared')
    print(CREDIT + ".")


if __name__ == "__main__":
    main()
