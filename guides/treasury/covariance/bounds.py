"""Which variance replacements leave a valid covariance matrix? Exact arithmetic, no downloads."""

from __future__ import annotations

import csv
import hashlib
import re
from datetime import date
from fractions import Fraction as F
from pathlib import Path

DIGEST = "6925f7955a62fb602391e6966d39a341991f5017765df510e15a8217efd885ad"
MATURITIES = "1M 2M 3M 6M 1Y 2Y 3Y 5Y 7Y 10Y 20Y 30Y".split()
YEARS = range(2022, 2026)
SOURCE = Path(__file__).resolve().parents[1] / "treasury.csv"


def level(text: str) -> int:
    """Treasury percent quoted to two decimals, as an integer number of basis points."""
    if re.fullmatch(r"-?\d+\.\d\d", text) is None:
        raise ValueError(f"Unexpected rate {text!r}")
    return int(text.replace(".", ""))


def rates(path: Path = SOURCE) -> dict[int, list]:
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("This comparison requires the pinned Treasury CSV")
    series = {y: [] for y in YEARS}
    with path.open(newline="", encoding="utf-8") as f:
        rows = csv.reader(f)
        if next(rows) != ["date"] + MATURITIES:
            raise ValueError("Unexpected maturities")
        prev = date.min
        for ds, *r in rows:
            d = date.fromisoformat(ds)
            if d <= prev or len(r) != len(MATURITIES):
                raise ValueError(f"Invalid observation {ds}")
            series[d.year].append((d, [level(x) for x in r]))
            prev = d
    return series


def changes(year: list, weekly: bool) -> list:
    """Use adjacent releases within one year, optionally taking the last release per ISO week."""
    if weekly:
        last = {d.isocalendar()[:2]: (d, values) for d, values in year}
        year = list(last.values())
    return [[y - x for x, y in zip(a, b, strict=True)] for (_, a), (_, b) in zip(year, year[1:])]


def sample_covariance(x: list) -> list:
    """Exact centered covariance of whole-basis-point increments, denominator n−1."""
    n = len(x)
    if n < 2:
        raise ValueError("Need at least two changes")
    cols = [list(c) for c in zip(*x, strict=True)]
    sums = [sum(c) for c in cols]
    return [
        [
            F(n * sum(s * t for s, t in zip(a, b)) - sums[i] * sums[j], n * (n - 1))
            for j, b in enumerate(cols)
        ]
        for i, a in enumerate(cols)
    ]


def inverse_diagonal(matrix: list) -> list:
    """Positive pivots certify a symmetric matrix is positive definite. All inputs are fractions."""
    n = len(matrix)
    a = [list(map(F, row)) + [F(i == j) for j in range(n)] for i, row in enumerate(matrix)]
    if any(
        len(row) != 2 * n or any(row[j] != a[j][i] for j in range(i)) for i, row in enumerate(a)
    ):
        raise ValueError("Expected a square symmetric matrix")
    for i in range(n):
        pivot = a[i][i]
        if pivot <= 0:
            raise ValueError("Need a positive definite baseline")
        a[i] = [s / pivot for s in a[i]]
        for j in range(n):
            if j != i:
                k = a[j][i]
                a[j] = [s - k * t for s, t in zip(a[j], a[i])]
    return [a[i][i + n] for i in range(n)]


def measures(path: Path = SOURCE, weekly: bool = False):
    data = rates(path)
    deltas = {y: changes(data[y], weekly) for y in YEARS}
    yield from proposals(deltas)


def proposals(deltas):
    """Run the same fixed-order substitutions on a different set of changes."""
    matrices = {y: sample_covariance(dx) for y, dx in deltas.items()}
    diag = {y: inverse_diagonal(m) for y, m in matrices.items()}
    for y in list(YEARS)[:-1]:
        m, new = matrices[y], matrices[y + 1]
        for i, tenor in enumerate(MATURITIES):
            others = [j for j in range(len(m)) if j != i]
            floor = m[i][i] - 1 / diag[y][i]
            pair, j = max((m[i][j] ** 2 / m[j][j], j) for j in others)
            target = new[i][i]
            if not 0 <= pair <= floor < m[i][i]:
                raise ArithmeticError("Inconsistent bounds")
            verdict = "pair" if target < pair else "joint" if target < floor else "pass"
            yield (
                dict(
                    year=y,
                    tenor=tenor,
                    changes=len(deltas[y]),
                    following=len(deltas[y + 1]),
                    base=m[i][i],
                    target=target,
                    pair=pair,
                    neighbor=MATURITIES[j],
                    floor=floor,
                    verdict=verdict,
                ),
                m,
            )


if __name__ == "__main__":
    from collections import Counter

    for weekly in (False, True):
        cases = [r for r, m in measures(weekly=weekly)]
        print("Weekly" if weekly else "Daily", dict(Counter(r["verdict"] for r in cases)))
        print("Year  Term       Old       New  Pair min    Min all  Result")
        for r in cases:
            print(
                r["year"],
                f"{r['tenor']:>5}",
                " ".join(f"{float(r[k]):9.4f}" for k in ("base", "target", "pair", "floor")),
                r["verdict"],
            )
