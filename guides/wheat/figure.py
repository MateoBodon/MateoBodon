"""Two maps of the March 24 overlap. Original counts in data/tiles.csv. Python 3.11+."""

from collections import defaultdict
import csv
from html import escape
import json
from math import sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
WHEAT = {"winter": "Winter wheat", "spring_durum": "Spring wheat and durum"}
# EPSG:5070 in meters. The upper left corner of cell (0, 0) in the 30 m product.
ORIGIN = (-2417835, 3321225)
SIDE = 512 * 30
DAY = "20260324"
DARK = "#234fc3"
RUST = "#ba4718"


def point(x, y):
    return ((x + 1540000) / 2080, (3080000 - y) / 2080)


def squares(resolution=2, source=DATA):
    """Merge 512-cell squares for display. All counts use the 30 m centers."""
    groups = defaultdict(lambda: {crop: [0, 0] for crop in WHEAT})
    with (source / "tiles.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = int(row["row"]) // resolution, int(row["col"]) // resolution
            for crop in WHEAT:
                n = int(row[crop])
                dry = int(row[DAY + "_" + crop])
                if not 0 <= dry <= n:
                    raise ValueError("Inconsistent crop counts")
                groups[key][crop][0] += n
                groups[key][crop][1] += dry
    return groups


def outline(source):
    borders = json.loads((source / "outlines.json").read_text())
    paths = []
    for border in borders.values():
        coords = [point(x, y) for x, y in border]
        path = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in coords) + "Z"
        paths.append(f'<path d="{path}"/>')
    return "\n".join(paths)


def chart(crop, resolution=2, source=DATA):
    """Disk area is proportional to mapped area, with a common scale for both crops.

    Where a square straddles D1, the outside share is an annulus around the D1+ disk.
    Empty squares have no mark. State outlines are geographical context only.
    """
    groups = squares(resolution, source)
    size = SIDE * resolution
    most = max(v[0] for block in groups.values() for v in block.values())
    scale = size / 2080 * 0.49 / sqrt(most)
    total = sum(block[crop][0] for block in groups.values())
    dry = sum(block[crop][1] for block in groups.values())
    label = WHEAT[crop]
    credit = (source / "CREDITS.txt").read_text().strip()
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="460" viewBox="0 0 1000 460" role="img" aria-labelledby="title desc">',
        f'<title id="title">{label}, 2025 crop map and March 24, 2026 drought</title>',
        f'<desc id="desc">In Montana, North Dakota, South Dakota and Minnesota, {dry:,} of {total:,} mapped cells ({100 * dry / total:.2f}%) fell in moderate drought or worse. Disk area indicates mapped area per {size / 1000:g} km square. Orange is D1 or worse. Blue is outside.</desc>',
        "<metadata>" + escape(credit) + "</metadata>",
        '<rect width="1000" height="460" rx="10" fill="#fafbf9"/>',
        '<g fill="#edf1f5" stroke="#8390a4" stroke-width="1.9" stroke-linejoin="round">',
        outline(source),
        "</g>",
    ]
    for color in (DARK, RUST):
        out.append(f'<g fill="{color}">')
        for (row, col), block in sorted(groups.items()):
            count, inside = block[crop]
            value = (count if inside < count else 0) if color == DARK else inside
            if value:
                x, y = point(ORIGIN[0] + size * (col + 0.5), ORIGIN[1] - size * (row + 0.5))
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{scale * sqrt(value):.3f}"/>')
        out.append("</g>")
    out.append(
        '<path d="M157 283v28 M589 49v26 M388 400h34 M839 388v20" stroke-width="2.1" stroke="#526378" fill="none"/>'
    )
    out.append(
        '<g font-family="Helvetica,Arial,sans-serif" text-anchor="middle" font-size="34" font-weight="bold" fill="#23344e">'
    )
    for s, x, y in [
        ("Montana", 157, 346),
        ("North Dakota", 589, 41),
        ("South Dakota", 255, 412),
        ("Minnesota", 839, 443),
    ]:
        out.append(f'<text x="{x}" y="{y}">{s}</text>')
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


def verify():
    for key in WHEAT:
        path = HERE / (key + ".svg")
        if path.read_bytes() != chart(key).encode():
            raise ValueError(f"{path.name} does not reproduce")
        print(path.name, "matches")


if __name__ == "__main__":
    verify()
