"""Measure information lost to four-band clipping on public Sentinel-2 training windows.

Run from this guide. The default checks the saved report and the float32 maps offline.
--region E11 or --rebuild uses the public GeoTIFF cache. For missing byte ranges set
OPEN_COG_ACCESS=1. No model, weights, lab imagery or held-out images are inputs.

Contains modified Copernicus Sentinel data 2020.
"""
import argparse
from collections import Counter
from itertools import combinations
import json
import statistics

import numpy as np

from design import BANDS, D, hashbytes
from rangeio import region, require

INDEX = "78e2e461425ead1246e986e056b4ef9299c0481af3611b20d41534ad6645faa4"
NOTICE = "Contains modified Copernicus Sentinel data 2020."
REPORT = D / "reference" / "clipping.json"
ORDER = ("red", "green", "blue", "nir")
CAPS = (3000, 3000, 3000, 5000)
FIELD, CROP = 160, 64
STARTS = FIELD - CROP + 1
LEVELS = 2**15


def check_encoding(limit):
    """Prove the integer grouping used below by enumerating the declared input range."""
    dn = np.arange(LEVELS)
    x = dn.astype("f4") / np.float32(10000)
    k = limit // 1000
    scaled = x * np.float32(10 / k)
    encoded = np.clip(scaled, 0, 1) * 2 - 1
    plain = scaled * 2 - 1
    full = dn.astype("f4") / np.float32(LEVELS - 1) * 2 - 1
    require(all(a.dtype == np.float32 for a in (encoded, plain, full)), "precision")
    require(np.all(encoded[limit:] == 1) and np.all(np.diff(encoded[:limit+1]) > 0),
            "unexpected float32 groups")
    back = np.clip((encoded + 1) / 2 * np.float32(k / 10), 0, 1)
    require(np.array_equal(np.rint(back * 10000), np.minimum(dn, limit)), "inverse")
    uncapped = (plain + 1) / 2 * np.float32(k / 10)
    require(np.array_equal(np.rint(uncapped * 10000), dn), "unclipped control")
    require(np.array_equal(np.rint((full + 1) / 2 * (LEVELS - 1)), dn), "full-range control")


def training():
    content = (D / "index.json").read_bytes()
    require(hashbytes(content) == INDEX, "input register changed")
    subset = [r for r in json.loads(content)["regions"] if r["split"] == "train"]
    require(len(subset) == len({r["region"] for r in subset}) == 35, "training regions")
    require(sum(len(r["windows"]) for r in subset) == 119, "training windows")
    return {r["region"]: r for r in sorted(subset, key=lambda r: r["region"])}


def fields(r):
    """Read one 10 m tile per band and the corresponding 20 m scene classification."""
    br, bc = r["block_row"], r["block_col"]
    require(tuple(r["band_order"]) == BANDS and r["split"] == "train", "sample")
    tiles = {}
    for key in (*BANDS, "scl"):
        meta = r["properties"][key]
        div = 2 if key == "scl" else 1
        if div == 1:
            band, = meta["raster:bands"]
            require(band["scale"] == 0.0001 and band["offset"] == 0
                    and band["bits_per_sample"] == 15 and band["nodata"] == 0, "units")
        tiles[key], rec = region(meta, r["epsg"], br // div, bc // div, 1024 // div)
        require(rec == r["assets"][key], "source range or decoded values changed")

    for w in r["windows"]:
        i, j = w["row"] - br, w["col"] - bc
        cube = np.stack([tiles[k][i:i+FIELD, j:j+FIELD] for k in BANDS])
        require(hashbytes(cube.tobytes()) == w["chip"], "window changed")
        require(0 < cube.min() and cube.max() < LEVELS, "missing or out-of-range reading")
        mask = tiles["scl"][i//2:i//2+80, j//2:j//2+80]
        require(hashbytes(mask.tobytes()) == w["mask"], "scene classification changed")
        require(mask.min() >= 4 and mask.max() <= 6 and (mask == 6).sum() <= 1280,
                "scene selection")
        yield cube[[BANDS.index(k) for k in ORDER]].reshape(4, -1).T.astype(np.int64)


def ratio_counts(raw, recovered):
    """Compare (N−R)/(N+R) by cross multiplication. Both denominators are positive."""
    r, n = raw[:, 0], raw[:, 3]
    a, b = recovered[:, 0], recovered[:, 3]
    return {
        "index_changed": int(np.count_nonzero(n*a != r*b)),
        "negative_to_positive": int(np.count_nonzero((n < r) & (b > a))),
        "positive_to_negative": int(np.count_nonzero((n > r) & (b < a))),
        "new_ties": int(np.count_nonzero((n != r) & (b == a))),
        "lost_ties": int(np.count_nonzero((n == r) & (b != a))),
    }


def start_range(a, b):
    """Half-open interval of crop origins that fit both positions on one axis."""
    return slice(max(0, max(a, b) - CROP + 1), min(STARTS, min(a, b) + 1))


def pairs(raw, recovered, region_id, window):
    """Repeated measurements count only in a group with distinct original inputs."""
    unique, group, counts = np.unique(recovered, axis=0, return_inverse=True, return_counts=True)
    group = group.ravel()
    rows = np.flatnonzero(counts[group] > 1)
    occupied = np.zeros((STARTS, STARTS), dtype=bool)
    opposite = np.zeros_like(occupied)
    totals = Counter(groups=0, pixels=0, spectra=0)
    examples = {}
    for key in np.unique(group[rows]):
        ids = rows[group[rows] == key].tolist()
        spectra = len({tuple(raw[t]) for t in ids})
        if spectra == 1:
            continue
        totals.update(groups=1, pixels=len(ids), spectra=spectra)
        for i, j in combinations(ids, 2):
            a, b = raw[i], raw[j]
            if np.array_equal(a, b):
                continue
            r1, c1 = divmod(i, FIELD)
            r2, c2 = divmod(j, FIELD)
            y, x = start_range(r1, r2), start_range(c1, c2)
            fits = y.start < y.stop and x.start < x.stop
            if fits:
                # Union over pairs. Never count a placement twice.
                occupied[y, x] = True
                if (a[3] - a[0]) * (b[3] - b[0]) < 0:
                    opposite[y, x] = True
            gap = int(abs(a[3] - b[3]))
            for sample, keep in (("window", True), ("crop", fits),
                                 ("same_visible", fits and np.array_equal(a[:3], b[:3]))):
                if keep and gap:
                    rank = (-gap, region_id, window, i, j)
                    if sample not in examples or rank < examples[sample][0]:
                        examples[sample] = (rank, {
                            "region": region_id, "window": window, "gap": gap,
                            "locations": [[r1+1, c1+1], [r2+1, c2+1]],
                            "readings": [a.tolist(), b.tolist()],
                            "recovered": unique[key].tolist(),
                        })
    totals["placements"] = int(occupied.sum())
    totals["opposite_sign_placements"] = int(opposite.sum())
    return totals, examples


def measure(r):
    totals, common = Counter(), Counter()
    best = {}
    for number, raw in enumerate(fields(r), 1):
        recovered = np.minimum(raw, CAPS)
        for i, band in enumerate(ORDER):
            totals[band + "_above"] += int((raw[:, i] > CAPS[i]).sum())
            totals[band + "_at"] += int((raw[:, i] == CAPS[i]).sum())
        require(np.array_equal((raw[:, 3] < raw[:, 0]) & (raw[:, 3] > 3000),
                               (raw[:, 3] < raw[:, 0]) & (recovered[:, 3] > recovered[:, 0])),
                "unexpected sign reversal")
        totals.update(ratio_counts(raw, recovered))
        common.update(ratio_counts(raw, np.minimum(raw, 5000)))
        counts, candidates = pairs(raw, recovered, r["region"], number)
        totals.update(counts)
        totals["windows_with_mergers"] += int(counts["groups"] > 0)
        for name, entry in candidates.items():
            if name not in best or entry[0] < best[name][0]:
                best[name] = entry
    totals["windows"] = len(r["windows"])
    return dict(totals), dict(common), best


def summarize(by_region, common):
    totals = Counter()
    for item in by_region.values():
        totals.update(item)
    totals["pixels_per_band"] = totals["windows"] * FIELD**2
    totals["possible_placements"] = totals["windows"] * STARTS**2
    for key in ("groups", "nir_above", "negative_to_positive"):
        totals["regions_with_" + key] = sum(r[key] > 0 for r in by_region.values())
    overall = Counter()
    for item in common.values():
        overall.update(item)
    return dict(totals), dict(overall)


def rebuild(regions):
    by_region, common, best = {}, {}, {}
    for key, r in regions.items():
        by_region[key], common[key], examples = measure(r)
        for label, entry in examples.items():
            if label not in best or entry[0] < best[label][0]:
                best[label] = entry
    stats, alt = summarize(by_region, common)
    return {
        "notice": NOTICE,
        "index_sha256": INDEX,
        "units": "0.0001 surface reflectance, red, green, blue, near infrared",
        "addresses": "one-based window in register order and [row, column] in that window",
        "summary": stats, "by_region": by_region,
        "common_ceiling": {"summary": alt, "by_region": common},
        "largest_gaps": {label: item for label, (_, item) in best.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choose = parser.add_mutually_exclusive_group()
    choose.add_argument("--region", help="check one region, e.g. E11")
    choose.add_argument("--rebuild", action="store_true", help="check all training regions")
    choose.add_argument("--json", action="store_true", help="recalculate and print the complete report")
    args = parser.parse_args()
    for cap in sorted(set(CAPS)):
        check_encoding(cap)
    regions = training()
    if args.json:
        print(json.dumps(rebuild(regions), indent=2, sort_keys=True))
        return
    report = json.loads(REPORT.read_bytes())
    local = report["by_region"]
    alt = report["common_ceiling"]
    require(report["index_sha256"] == INDEX and report["notice"] == NOTICE, "report source")
    require(set(local) == set(alt["by_region"]) == set(regions), "coverage")
    require(summarize(local, alt["by_region"]) == (report["summary"], alt["summary"]), "summary")
    print(NOTICE)
    if args.rebuild:
        require(rebuild(regions) == report, "reconstructed report differs")
        print("Rebuilt all training regions, including masks and example selection.")
    elif args.region:
        if args.region not in regions:
            parser.error("choose a training region, e.g. E11")
        here, same, best = measure(regions[args.region])
        require(here == local[args.region] and same == alt["by_region"][args.region], "region")
        for key, example in report["largest_gaps"].items():
            if example["region"] == args.region:
                require(best[key][1] == example, "regional example")
        print(args.region, here)
    else:
        print("Checked the saved regional totals and both float32 controls offline.")
    median = statistics.median(r["nir_above"] / (r["windows"] * FIELD**2) for r in local.values())
    print(f"Median regional share above the infrared ceiling: {median:.4%}")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
