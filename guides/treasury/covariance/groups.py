"""Rebuild the daily subset chart and enumerate its three maturity choices, using fractions."""

import argparse
import csv
import sys

from bounds import measures
from witnesses import subset_floors

# The ten-year comparison was specified first. The two others pass every pair test.
CASES = {"10Y": 60, "1M": 10, "2M": 6}


def groups():
    for case, matrix in measures():
        term = case["tenor"]
        if case["year"] != 2023 or term not in CASES:
            continue
        for size in (2, 3, 4):
            for group, floor in subset_floors(case, matrix, size):
                yield term, group, floor, case["target"]


def table(file):
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["term", "size", "group", "floor", "target", "result"])
    for term, group, floor, target in groups():
        writer.writerow(
            [
                term,
                len(group),
                "-".join(group),
                f"{float(floor):.10f}",
                f"{float(target):.10f}",
                "fail" if floor > target else "pass",
            ]
        )


def chart(term):
    """Each tick marks a minimum variance, measured on the same scale within this chart."""
    rows = {size: [] for size in (2, 3, 4)}
    for name, group, floor, t in groups():
        if term == name:
            rows[len(group)].append(floor)
            target = t
    limit = CASES[term]
    start, end = 22, 498

    def position(value):
        if not 0 <= value <= limit:
            raise ValueError("Mark outside chart")
        return start + float(value) / limit * (end - start)

    border = position(target)
    blue, orange, ink = "#2353be", "#ad3d10", "#162848"
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 368" width="780" height="552" role="img">',
        f"<title>Minimum variance for the {term} yield change, in squared basis points</title>",
        "<desc>" + description(term, rows, target) + "</desc>",
        '<rect width="520" height="368" rx="6" fill="#ffffff"/>',
        f'<g font-family="Arial, sans-serif" font-size="20" fill="{ink}">',
        f'<text x="{border:.2f}" y="29" font-weight="bold" text-anchor="middle">2024 · {float(target):.2f}</text>',
    ]
    for i, (label, floors) in enumerate(zip(("Pairs", "Triples", "Groups of four"), rows.values())):
        y = 78 + i * 94
        count = sum(f > target for f in floors)
        color = orange if count else ink
        lines.extend(
            [
                f'<text x="{start}" y="{y - 12}">{label}</text>',
                f'<text x="{end}" y="{y - 12}" text-anchor="end" fill="{color}" font-weight="bold">{count} of {len(floors)} fail</text>',
                f'<rect x="{start}" y="{y}" width="{border - start:.2f}" height="38" fill="#eef3ff"/>',
                f'<rect x="{border:.2f}" y="{y}" width="{end - border:.2f}" height="38" fill="#fff1e8"/>',
            ]
        )
        for floor in sorted(floors):
            color = orange if floor > target else blue
            lines.append(
                f'<path d="M{position(floor):.3f} {y + 3}v32" fill="none" stroke="{color}" stroke-opacity=".78" stroke-width="2.2"/>'
            )
        lines.append(
            f'<path d="M{border:.2f} {y - 6}v50" stroke="{ink}" stroke-dasharray="5 3" stroke-width="2.4"/>'
        )
    step = {"10Y": 10, "1M": 2, "2M": 1}[term]
    for value in range(0, limit + 1, step):
        lines.append(f'<text x="{position(value):.2f}" y="332" text-anchor="middle">{value}</text>')
    lines.extend(
        ['<text x="260" y="358" text-anchor="middle">Minimum variance (bp²)</text>', "</g></svg>"]
    )
    return "\n".join(lines)


def description(term, rows, target):
    names = {2: "pairs", 3: "triples", 4: "groups of four"}
    parts = [
        f"{term} daily changes. With the other 2023 entries held fixed, these groups require more than the 2024 variance of {float(target):.2f} squared basis points"
    ]
    for k, floors in rows.items():
        parts.append(f"{sum(f > target for f in floors)} of {len(floors)} {names[k]}")
    return ". ".join(parts) + "."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figure", choices=CASES, help="write one SVG instead of the table")
    args = parser.parse_args()
    if args.figure:
        print(chart(args.figure))
    else:
        table(sys.stdout)
