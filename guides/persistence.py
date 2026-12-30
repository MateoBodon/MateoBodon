"""First hits and permanent starts for the corrected Learning from Prices rule.

Python 3.10+ and the standard library suffice. Run python3 persistence.py.
Use --csv starts.csv to export each stable result. Use --check control.csv
to compare against the reproduction's separate, direct iteration.
The derivation, conventions and source are in persistence.md.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from typing import NamedTuple

LIMITS = {"0.05": 20, "0.01": 100, "0.001": 1_000, "0.0001": 10_000}
CUTOFF = 1_000
MISSING = "NOT_ATTAINED_BY_1000"


class Starts(NamedTuple):
    first: int
    through_1000: int | None
    permanent: int


@dataclass(frozen=True)
class Orbit:
    e: F
    delta: F
    amplitude: F

    def __post_init__(self) -> None:
        if not (0 <= self.e < 1 and 0 <= self.delta < 1 and self.amplitude >= 0):
            raise ValueError("The comparison requires a stable path")

    def error(self, k: int) -> F:
        if k < 1:
            raise ValueError("The proxy is not an output")
        x = (-self.e) ** k
        return self.amplitude * abs(x) / (1 + self.delta * x)

    def first_on(self, parity: int, inverse: int) -> int:
        """Search outputs 1, 3, ... or 2, 4, ... for error <= 1/inverse."""
        offset = 1 if parity else 2
        if inverse <= 0 or parity not in (0, 1):
            raise ValueError("Expected a positive reciprocal and parity 0 or 1")
        # Clear the positive denominator. The sign of the delta term
        # depends only on the parity of the output.
        factor = inverse * self.amplitude + (self.delta if parity else -self.delta)
        a, b = factor.as_integer_ratio()
        p, q = self.e.as_integer_ratio()

        def passes(index: int) -> bool:
            k = offset + 2 * index
            return a * p**k <= b * q**k

        if passes(0):
            return offset
        lo, hi = 0, 1
        while not passes(hi):
            lo, hi = hi, hi * 2
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if passes(mid):
                hi = mid
            else:
                lo = mid
        return offset + 2 * hi

    def per_weight(self, inverse: int) -> int:
        """First permanent start if each error uses its own stationary scale.

        When e>0, expected supply has the largest proportional error.
        At e=0 the rule returns the exact fixed vector, including its zero.
        """
        relative = Orbit(self.e, self.delta, 1 + self.delta if self.e else F(0))
        return relative.starts(inverse).permanent

    def starts(self, inverse: int) -> Starts:
        odd = self.first_on(1, inverse)
        even = self.first_on(0, inverse)
        # The preceding update of the later parity was its last miss.
        permanent = max(odd, even) - 1
        # If the last (even) update fails there is no qualifying suffix.
        finite = min(permanent, CUTOFF) if even <= CUTOFF else None
        return Starts(min(even, odd), finite, permanent)


def model(a: F, b: F, c: F, h: F) -> Orbit | None:
    """Risk aversion 2. No comparison at unstable or marginal settings."""
    if min(a, b, c, h) <= 0 or h > 1:
        raise ValueError("Expected positive variances and 0 < h <= 1")
    e = h * (1 - h) / (h * h + 4 * b * c)
    if e >= 1:
        return None
    z = -2 * b / h
    r0 = 1 + b / (a * h)
    s = (1 + e) / (r0 + e)
    q = -e * z / (r0 + e)
    delta = e * (1 - s)
    norm = max(1 - s, s, q, abs(z) * s)
    amplitude = max(delta * s, delta * abs(z) * s, (1 + delta) * q) / norm
    return Orbit(e, delta, amplitude)


def example(n: int) -> Orbit:
    if type(n) is not int or n < 1:
        raise ValueError("Expected a positive integer")
    orbit = model(F(19, 80), F(1, 100), 2 + F(6, n), F(2, 5))
    if orbit != Orbit(F(n, n + 1), F(2*n, 40*n + 21), F(2*n, 40*n + 21)):
        raise ArithmeticError("The example disagrees with the reduced formula")
    return orbit


class Setting(NamedTuple):
    design: str
    h_percent: int
    i: int | None
    j: int | None
    band: str


def designs():
    """Return the reproduction's 8,100 grid points and 100 sweep settings."""
    for m in range(1, 101):
        h = F(m, 100)
        for i, j in product(range(-4, 5), repeat=2):
            b, c = F(2**(i + 4), 100), F(2**(j + 4), 100)
            yield ("grid", m, i, j), model(F(4, 25), b, c, h)
        yield ("sweep", m, None, None), model(F(4, 25), F(3, 25), F(1, 10), h)


def calculate() -> tuple[dict[Setting, Starts], dict[Setting, int]]:
    results, own = {}, {}
    for setting, orbit in designs():
        if orbit is None:
            continue
        for band, inverse in LIMITS.items():
            key = Setting(*setting, band)
            results[key] = orbit.starts(inverse)
            own[key] = orbit.per_weight(inverse)
            if own[key] < results[key].permanent:
                raise ArithmeticError(f"Stricter test gave an earlier start at {key}")
    return results, own


def check(results: dict[Setting, Starts], path: Path) -> None:
    """Compare both finite answers with the pinned reproduction's CSV."""
    seen = set()
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = Setting(row["design"], int(row["h_percent"]),
                          int(row["i"]) if row["i"] else None,
                          int(row["j"]) if row["j"] else None, row["band"])
            if key in seen or key not in results:
                raise ValueError(f"Duplicate or unexpected comparison at {key}")
            seen.add(key)
            hit, start, _ = results[key]
            pair = str(hit) if hit <= CUTOFF else MISSING, str(start) if start else MISSING
            if pair != (row["new_first_pass"], row["new"]):
                raise ValueError(f"Direct iteration disagrees at {key}")
    if len(seen) != len(results):
        raise ValueError("The direct comparison is incomplete")
    print(f"Both finite answers agree with direct iteration in all {len(seen):,} comparisons.")


def report(name: str, results: dict[Setting, Starts], own: dict[Setting, int]) -> None:
    rows = {key: value for key, value in results.items() if key.design == name}
    early = {k: s for k, s in rows.items() if s.first < s.permanent}
    visible = sum(s.first + 1 <= CUTOFF for s in early.values())
    outside = [s for s in rows.values() if not s.through_1000]
    exceptions = sum(s.permanent != s.through_1000 for s in rows.values() if s.through_1000)
    counts = Counter(key.band for key in early)
    print(f"\n{name.capitalize()} ({len(rows):,} comparisons)")
    print(f"First hit followed by a miss: {len(early)} ({visible} by update 1,000)")
    print("By limit: " + ", ".join(f"{100/d:g}% → {counts[b]}" for b, d in LIMITS.items()))
    if early:
        longest = max(early, key=lambda k: early[k].permanent - early[k].first)
        print(f"Longest gap among those cases: {longest} → {early[longest]}")
    print(f"Qualifying starts through 1,000 that later fail: {exceptions}")
    print(f"No qualifying start through 1,000: {len(outside)}")
    if outside:
        starts = [s.permanent for s in outside]
        print(f"Their first permanent starts range from {min(starts):,} to {max(starts):,}.")
    later = sum(own[k] > rows[k].permanent for k in rows)
    beyond = sum(own[k] > CUTOFF for k in rows)
    print(f"With a separate limit on each weight: {later:,} later starts, {beyond} beyond 1,000.")
    if name == "grid":
        for limit in LIMITS:
            k = Setting("grid", 50, -4, -4, limit)
            print(f"  Half informed at i = j = −4, {100/LIMITS[limit]:g}%: "
                  f"{rows[k].permanent:,} together → {own[k]:,} separately")


def diagram(orbit: Orbit, *, outside: bool = False) -> str:
    """Plot each parity separately. Only the final SVG coordinates are rounded."""
    if outside:
        start, stop = 2, 1500
        marks = [(2, "2"), (500, "500"), (1000, "1,000"), (1221, "1,221")]
        labels = [F(53, 10), F(5), F(46, 10)]
        lo, hi = F(44, 10), F(54, 10)
        even, odd = 1000, 1221
        caption = ("Every even update meets the 5% limit. Update 1,000 passes, "
                   "but the odd updates miss until 1,221.")
    else:
        start, stop = 50, 150
        marks = [(50, "50"), (70, "70"), (100, "100"), (133, "133"), (150, "150")]
        labels = [F(56, 10), F(5), F(44, 10)]
        lo, hi = F(423, 100), F(59, 10)
        even, odd = 70, 133
        caption = ("The first even update inside the 5% limit is 70. "
                   "The first odd update inside it is 133.")
    ink, muted, blue, rust = "#13213b", "#445570", "#1249b9", "#a73d16"
    left, right, top, floor = 73, 438, 39, 262
    x = lambda k: left + (right-left) * (k-start)/(stop+1-start)
    y = lambda p: top + (floor-top) * float((hi-p)/(hi-lo))
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="464" height="335" '
           'viewBox="0 0 464 335" role="img" font-family="Arial, sans-serif" font-size="20">',
           f'<title>{caption}</title>',
           '<rect width="464" height="335" rx="5" fill="#fafbf9"/>']

    def label(px, py, text, color=ink, anchor="middle", bold=False):
        weight = ' font-weight="bold"' if bold else ""
        out.append(f'<text x="{px:.1f}" y="{py:.1f}" fill="{color}" '
                   f'text-anchor="{anchor}"{weight}>{text}</text>')

    label(left, 26, "Relative error", ink, "start", True)
    for val in labels:
        floorline = 'stroke-dasharray="6,5"' if val == 5 else ""
        color = ink if val == 5 else "#d2d9e4"
        out.append(f'<path d="M{left} {y(val):.2f}H{right}" stroke="{color}" '
                   f'stroke-width="1.5" {floorline}/>')
        label(left-10, y(val)+7, f"{float(val):g}%", ink if val == 5 else muted,
              "end", val == 5)
    out.append(f'<path d="M{left} {floor}H{right}" stroke="#8b97ac"/>')
    for k, text in marks:
        focus = k in (even, odd)
        color = (blue if k == even else rust) if focus else muted
        out.append(f'<path d="M{x(k):.2f} {floor}v6" stroke="{color}"/>')
        inset = (-8 if k == even else 8) if outside and focus else 0
        label(x(k)+inset, 293, text, color, bold=focus)
    label((left+right)/2, 323, "Update", muted)

    for parity, index, color, name in ((0, even, blue, "Even"), (1, odd, rust, "Odd")):
        points = []
        for k in range(start + parity, stop + 1 + parity, 2):
            py = y(100 * orbit.error(k))
            points.append(f"{x(k):.2f},{py:.2f}")
            if k == index:
                marker = py
        out.append(f'<polyline fill="none" stroke="{color}" stroke-width="3.2" '
                   f'points="{" ".join(points)}"/>')
        out.append(f'<circle cx="{x(index):.2f}" cy="{marker:.2f}" '
                   f'r="5.3" stroke="{color}" stroke-width="3" fill="#fafbf9"/>')
        k = 2 * ((start + stop) // 4) + parity
        label(x(k), y(100 * orbit.error(k)) + (-14 if parity or outside else 31),
              name, color, bold=True)
    return "\n".join(out + ["</svg>", ""])


def grid_figure() -> str:
    orbit = model(F(4, 25), F(1, 100), F(1, 100), F(1, 2))
    if orbit is None:
        raise ArithmeticError("Expected a stable setting")
    return diagram(orbit)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="write a new CSV of all stable cases")
    parser.add_argument("--check", type=Path, help="CSV exported by compare_starts.py")
    parser.add_argument("--figure", type=Path, help="write a new SVG for the grid example")
    args = parser.parse_args()
    results, own = calculate()
    if args.check:
        check(results, args.check)
    for design in ("grid", "sweep"):
        report(design, results, own)
    orbit = example(25_000)
    print(f"\nOutside the grid (n = 25,000, 5%): {orbit.starts(20)}")
    for k in (1, 2, 999, 1000, 1001, 1219, 1220, 1221):
        print(f"  {k:>4}   {float(orbit.error(k) * 100):.8f}%")
    if args.figure:
        with args.figure.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(grid_figure())
    if args.csv:
        with args.csv.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(Setting._fields + Starts._fields + ("per_weight",))
            for key, value in results.items():
                writer.writerow(key + value + (own[key],))


if __name__ == "__main__":
    main()
