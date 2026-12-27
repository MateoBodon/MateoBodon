"""Turn a completed holdout into charts for a methods note. Does not run inference.

All fields use the same gray scale and the same diverging error scale. Every tile
is a derived graphic, reduced to an indexed color palette. No raw bands are exported.
Contains modified Copernicus Sentinel data 2020.
"""

from pathlib import Path
import argparse
import json
import struct
import zlib
from hashlib import sha256

import numpy as np

METHODS = ("multi", "nir", "masked", "cubic")
CREDIT = "Contains modified Copernicus Sentinel data 2020"
GRAY_LOW, GRAY_HIGH = 0.05, 0.58
LIMIT = 0.01
SCALE = 1000


def require(ok, why):
    if not ok:
        raise ValueError(why)


def colors():
    """One palette with 145 gray levels and 111 diverging levels, centered at index 200."""
    gray = np.linspace([14, 25, 40], [251, 252, 250], 145)
    center = np.array([249, 249, 245])
    left, right = np.array([17, 65, 171]), np.array([157, 54, 16])
    t = (np.arange(1, 56, dtype=np.float64)[:, None] / 55) ** 0.65
    blue = center + t[::-1] * (left - center)
    orange = center + t * (right - center)
    return np.rint(np.vstack([gray, blue, center, orange])).astype(np.uint8)


def gray(x):
    return np.rint(144 * np.clip((x - GRAY_LOW) / (GRAY_HIGH - GRAY_LOW), 0, 1)).astype(np.uint8)


def tint(d):
    return (200 + np.rint(55 * np.clip(d / LIMIT, -1, 1))).astype(np.uint8)


def png(tile, destination):
    """Indexed PNG with a data attribution, no source metadata and no embedded filenames."""

    def chunk(kind, value):
        return (
            struct.pack(">I", len(value))
            + kind
            + value
            + struct.pack(">I", zlib.crc32(kind + value))
        )

    height, width = tile.shape
    data = b"".join(b"\0" + row.tobytes() for row in tile)
    content = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0))
        + chunk(b"PLTE", colors().tobytes())
        + chunk(b"tEXt", ("Description\0" + CREDIT + ". Comparison by OpenAI Codex.").encode())
        + chunk(b"IDAT", zlib.compress(data, level=9))
        + chunk(b"IEND", b"")
    )
    destination.write_bytes(content)


def maps(x, pred):
    """Columns 0–5 are the coarse input, reference and four reconstructions. Columns
    6–8 compare absolute pixel errors with infrared alone, masked color and cubic."""
    from operators import degrade

    require(x.ndim == 3 and x.shape[1:] == (160, 160), "expected fields of 160 × 160")
    low = degrade(x).repeat(4, axis=1).repeat(4, axis=2)
    planes = [gray(low), gray(x)] + [gray(pred[m]) for m in METHODS]
    residuals = {m: np.abs(pred[m] - x) for m in METHODS}
    changes = [residuals["multi"] - residuals[m] for m in METHODS[1:]]
    planes += [tint(d) for d in changes]
    tile = np.concatenate([v[:, 32:-32, 32:-32] for v in planes], axis=2)
    return tile.reshape(-1, 864)


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)

    def read(path):
        return json.loads((source / path).read_text(encoding="utf8"))

    meta = read("index.json")
    test = {r["region"]: r for r in meta["regions"] if r["split"] == "test"}
    result = read("holdout/decision.json")
    truth = read("holdout/predictions.json")
    score = read("holdout/scores.json")["nominal"]
    order = result["order"]
    require(
        order[11] == result["median_display"] and set(test) == set(order) and len(order) == 24,
        "site order",
    )
    rows = []
    with np.load(source / "holdout/nominal.npz", allow_pickle=False) as archive:
        for name in order:
            region = test[name]
            dn = np.load(source / "data/test" / f"{name}.npy", allow_pickle=False)
            require(sha256(dn.tobytes()).hexdigest() == region["chip"], "changed source field")
            x = dn[:, 3].astype(np.float64) * 0.0001
            pred = {m: archive[name + "--" + m] for m in METHODS}
            rmse = {}
            detail = []
            for m, a in pred.items():
                require(sha256(a.tobytes()).hexdigest() == truth[name][m], "changed reconstruction")
                errors = (a - x)[:, 32:-32, 32:-32]
                rmse[m] = np.sqrt(np.mean(errors**2)).item()
                require(abs(rmse[m] - score[name]["methods"][m]["rmse"]) < 1e-13, "metric mismatch")
            for i, site in enumerate(region["windows"]):
                field = {
                    m: np.sqrt(np.mean((a[i, 32:-32, 32:-32] - x[i, 32:-32, 32:-32]) ** 2)).item()
                    for m, a in pred.items()
                }
                detail.append(
                    dict(lat=round(site["lat"], 4), lon=round(site["lon"], 4), rmse=field)
                )
            rows.append(
                dict(
                    region=name,
                    date=region["timestamp"][:10],
                    scene=region["item"],
                    rmse=rmse,
                    fields=detail,
                )
            )
            png(maps(x, pred), out / f"{name}.png")
    require(sum(len(r["fields"]) for r in rows) == 87, "incomplete fields")
    draws = np.random.default_rng(271828).integers(len(order), size=(20000, len(order)))
    primary = result["primary"]
    summary = {}
    for key in METHODS[1:]:
        measurements = {row["region"]: row["rmse"] for row in rows}
        values = np.array([[measurements[s][m] for m in ("multi", key)] for s in sorted(order)])
        difference = values[:, 0] - values[:, 1]
        samples = difference[draws].mean(axis=1)
        interval = np.quantile(samples, [0.025, 0.975]).tolist()
        summary[key] = dict(
            mean=values.mean(axis=0).tolist(),
            diff=float(difference.mean()),
            relative=float(difference.mean() / values[:, 1].mean()),
            interval=interval,
            wins=int((difference < 0).sum()),
        )
    require(
        np.allclose(summary["nir"]["interval"], primary["interval"], atol=1e-14, rtol=0),
        "paired interval",
    )
    data = dict(
        credit=CREDIT, rows=rows, summary=summary, gray=[GRAY_LOW, GRAY_HIGH], maximum=LIMIT
    )
    (out / "fields.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print(f"{len(rows)} regions, 87 fields, nine derived views per field. {CREDIT}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--out", type=Path, default=Path("figures"))
    args = parser.parse_args()
    build(args.source.resolve(), args.out)
