"""Reproduce a regional score with saved coefficients, NumPy and pyproj.

This independent implementation uses matrix products for the filters and each
neural layer. It does not need PyTorch, SciPy, Rasterio or training data.
Contains modified Copernicus Sentinel data 2020.
"""

import argparse
import csv
import json

import numpy as np

from design import BANDS, D, hashbytes
from rangeio import region, require

REF = D / "reference"
WEIGHTS = REF / "weights"
MODES = ("nir", "multi", "masked")
SEEDS = (101, 293, 919)


def check_file(name):
    """Reject accidental changes to the published inputs before opening them."""
    hashes = {
        k: v
        for v, k in (line.split("  ", 1) for line in (D / "SHA256SUMS").read_text().splitlines())
    }
    local = name.relative_to(D).as_posix()
    require(hashes.get(local) == hashbytes(name.read_bytes()), f"unexpected content in {local}")
    return name


def read_field(item):
    """Decode only the four chosen tiles. Check each tile and crop against the manifest."""
    row, col = item["block_row"], item["block_col"]
    grouped = []
    for name in BANDS:
        grid, record = region(item["properties"][name], item["epsg"], row, col, 1024)
        require(record == item["assets"][name], "the public image or its decoder changed")
        grouped.append(grid)
    scenes = np.stack(grouped)
    crops = []
    for entry in item["windows"]:
        i, j = entry["row"] - row, entry["col"] - col
        chip = np.ascontiguousarray(scenes[:, i : i + 160, j : j + 160])
        require(
            chip.shape == (4, 160, 160) and hashbytes(chip.tobytes()) == entry["chip"],
            "crop mismatch",
        )
        crops.append(chip)
    batch = np.stack(crops)
    require(hashbytes(batch.tobytes()) == item["chip"], "region mismatch")
    return batch.astype(np.float64) * 0.0001


def operators():
    """Each row of either matrix sums to one. Symmetry repeats the boundary pixel."""
    identity = np.eye(160)
    padded = np.pad(identity, ((3, 3), (0, 0)), mode="symmetric")
    kernel = np.exp(-0.5 * (np.arange(-3, 4) / 0.6) ** 2)
    smoothed = sum(w * padded[i : i + 160] for i, w in enumerate(kernel / kernel.sum()))
    reduce = smoothed.reshape(40, 4, 160).mean(axis=1)

    coarse = np.pad(np.eye(40), ((2, 2), (0, 0)), mode="symmetric")
    distance = abs(((np.arange(160) + 0.5) / 4 - 0.5)[:, None] - np.arange(-2, 42))
    t = np.minimum(2, distance)
    weights = np.where(t <= 1, 1 - t * t * (2.5 - 1.5 * t), 0.5 * (2 - t) ** 2 * (1 - t))
    expand = weights @ coarse
    return reduce, expand


def layer(x, w, b):
    """Cross-correlate using one row per spatial position and a zero-padded border."""
    pad = np.pad(x, ((0, 0), (1, 1), (1, 1)))
    view = np.lib.stride_tricks.sliding_window_view(pad, (3, 3), axis=(1, 2))
    rows = view.transpose(1, 2, 0, 3, 4).reshape(1600, -1)
    out = rows @ w.reshape(len(b), -1).T + b
    return out.T.reshape(len(b), 40, 40)


def shuffle(x):
    """Place each set of 16 network outputs in row-major order inside one 4 × 4 block."""
    return x.reshape(4, 4, 40, 40).transpose(2, 0, 3, 1).reshape(160, 160)


def delta(x, state):
    for n in ("0", "2", "4", "6"):
        x = layer(x, state[n + ".weight"], state[n + ".bias"])
        if n != "6":
            x = np.maximum(x, 0)
    return shuffle(x).astype(np.float64)


def load_model():
    stats = np.load(check_file(WEIGHTS / "stats.npy"), allow_pickle=False)
    weights = {}
    for mode in MODES:
        weights[mode] = []
        for seed in SEEDS:
            path = WEIGHTS / f"{mode}-{seed}-1536.npz"
            with np.load(check_file(path), allow_pickle=False) as params:
                weights[mode].append({k: params[k] for k in params.files})
    return stats, weights


def predict(high, stats, weights):
    down, up = operators()
    lo = down @ high @ down.T
    base = up @ lo[:, 3] @ up.T
    out = {"cubic": base}
    norm = ((lo - stats[0, :, None, None]) / stats[1, :, None, None]).astype(np.float32)
    for mode, states in weights.items():
        x = norm.copy()
        if mode == "masked":
            x[:, :3] = 0
        if mode == "nir":
            x = x[:, 3:]
        additions = [np.mean([delta(chip, state) for state in states], axis=0) for chip in x]
        out[mode] = base + 0.03 * np.stack(additions)
    return out


def run(site):
    index = json.loads(check_file(D / "index.json").read_text())
    cases = {row["region"]: row for row in index["regions"] if row["split"] == "test"}
    if site not in cases:
        raise SystemExit("Choose a held-out region from " + ", ".join(sorted(cases)))
    with check_file(REF / "regional-measures.csv").open(newline="") as f:
        expected = {
            r["estimator"]: float(r["rmse"])
            for r in csv.DictReader(f)
            if r["condition"] == "nominal" and r["region"] == site
        }
    high = read_field(cases[site])
    output = predict(high, *load_model())
    scores = {}
    print(f"{site} · {len(high)} fields · 96 × 96 interior")
    for mode, v in output.items():
        err = (high[:, 3] - v)[:, 32:-32, 32:-32]
        scores[mode] = np.sqrt(np.mean(err**2)).item()
        diff = abs(scores[mode] - expected[mode])
        print(f"{mode:>8}   error {scores[mode]:.8f}   absolute discrepancy {diff:.2g}")
        require(diff < 1e-7, f"{mode} mismatch")
    print("Contains modified Copernicus Sentinel data 2020.")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", nargs="?", default="A03", help="test region, default A03")
    run(parser.parse_args().site)
