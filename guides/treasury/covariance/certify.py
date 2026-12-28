"""Certify minimum cross-covariance movement under the reference condition cap.

Python 3.11+, NumPy. Run python certify.py or python certify.py --csv.
NumPy proposes witnesses. Fractions and integers decide the reported bounds.
"""

from __future__ import annotations

import argparse
import csv
import sys
from fractions import Fraction as F
from math import ceil, floor, isqrt, lcm
from statistics import median

import numpy as np
from bounds import MATURITIES, measures
from cap import nearest_at_cap
from repairs import assemble, separate


def dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def pencil(M, weight=F(1)):
    """Test positive definiteness of sign * (M - z diag(weight,1,...))."""
    if not M or any(
        len(row) != len(M) or any(row[j] != M[j][i] for j in range(i)) for i, row in enumerate(M)
    ):
        raise ValueError("Expected a symmetric matrix")
    d = lcm(weight.denominator, *(x.denominator for row in M for x in row))
    W = [int(weight * d)] + [d] * (len(M) - 1)
    A = [[int(x * d) for x in row] for row in M]

    def positive(z, sign):
        # Fraction-free elimination. The successive pivots are leading minors.
        R = [
            [
                sign * (z.denominator * x - (z.numerator * W[i] if i == j else 0))
                for j, x in enumerate(row)
            ]
            for i, row in enumerate(A)
        ]
        prev = 1
        while R:
            pivot, *v = R[0]
            if pivot <= 0:
                return False
            R = [[(pivot * x - row[0] * y) // prev for x, y in zip(row[1:], v)] for row in R[1:]]
            prev = pivot
        return True

    return positive


def bracket(test, estimate, sign):
    """Enclose one extreme eigenvalue by testing the two sides of a shift."""
    mid, radius = F(float(estimate)), F(1, 10**9)
    lo, hi = mid - radius, mid + radius

    def below(z):
        return test(z, sign) if sign == 1 else not test(z, sign)

    if not below(lo) or below(hi):
        raise ArithmeticError("Reference eigenvalue outside the initial bracket")
    for _ in range(28):
        mid = (lo + hi) / 2
        if below(mid):
            lo = mid
        else:
            hi = mid
    return lo, hi


def gram(matrix):
    """Turn approximate dual directions into an exactly PSD rational matrix."""
    values, vectors = np.linalg.eigh(matrix)
    # At most two kernel directions are needed. Any Gram factors give a valid bound.
    factors = vectors[:, -2:] * np.sqrt(np.maximum(values[-2:], 0))
    V = [list(map(F, row)) for row in factors]
    return [[dot(x, y) for y in V] for x in V]


def dual(M, fit, cap):
    """Lower bound on squared movement at a relaxed cap."""

    def trace(A):
        return sum(row[i] for i, row in enumerate(A))

    Y, Z = gram(fit.lower_dual), gram(fit.upper_dual)
    scale = trace(Y) / (cap * trace(Z))
    if scale <= 0:
        raise ArithmeticError("No positive dual factors")
    D = [[scale * z - y for y, z in zip(u, v, strict=True)] for u, v in zip(Y, Z, strict=True)]
    # D = Z - Y after enforcing tr(Y) = cap * tr(Z).
    return 2 * sum(dot(u, v) for u, v in zip(D, M, strict=True)) - 4 * dot(D[0][1:], D[0][1:])


def primal(M, fit, cap, C):
    """Upper bound at a stricter cap. Move inward until both pencils pass."""
    x, ell = list(map(F, fit.x)), F(fit.scale)
    lo, hi = np.linalg.eigvalsh(C)[[0, -1]]
    center = (F(lo) + F(hi) / cap) / 2
    for power in range(15, 3, -1):
        w = F(1, 10**power)
        s = (1 - w) * ell + w * center
        y = [(1 - w) * z for z in x]
        T = [[M[0][0]] + y] + [[z] + row[1:] for z, row in zip(y, M[1:], strict=True)]
        test = pencil(T)
        if s > 0 and test(s, 1) and test(cap * s, -1):
            return sum((u - v) ** 2 for u, v in zip(y, M[0][1:], strict=True))
    raise ArithmeticError("No verified feasible point")


def root(q):
    """Outward bounds on a nonnegative square root."""
    unit = 10**18
    n = isqrt(q.numerator * unit**2 // q.denominator)
    return F(n, unit), F(n + 1, unit)


def certify(case, matrix):
    """Enclose reference movement, minimum movement and percent saved for one failure."""
    a, b, C, t = separate(case, matrix)
    h, H = np.linalg.eigvalsh(assemble(t, np.sqrt(t / a) * b, C))[[0, -1]]
    fit = nearest_at_cap(C, b, t, H / h)
    i = MATURITIES.index(case["tenor"])
    order = [i] + [j for j in range(len(matrix)) if j != i]
    M = [[matrix[j][k] for k in order] for j in order]
    a, t = M[0][0], case["target"]
    # Congruence removes the irrational correlation-preserving scale sqrt(t/a).
    test = pencil(M, a / t)
    h0, h1 = bracket(test, h, 1)
    H0, H1 = bracket(test, H, -1)
    if not 0 < h0 < h1 < H0 < H1 or not 0 < t < a:
        raise ArithmeticError("Invalid reference bounds")
    M[0][0] = t
    low = dual(M, fit, H1 / h0)
    high = primal(M, fit, H0 / h1, C)
    if not 0 < low <= high:
        raise ArithmeticError("Inconsistent movement bounds")
    norm = root(dot(M[0][1:], M[0][1:]))
    d = root(t / a)
    keep = norm[0] * (1 - d[1]), norm[1] * (1 - d[0])
    move = root(low)[0], root(high)[1]
    if not 0 < move[0] <= move[1] < keep[0] <= keep[1]:
        raise ArithmeticError("Strict savings not certified")
    savings = 100 * (1 - move[1] / keep[0]), 100 * (1 - move[0] / keep[1])
    return keep, move, savings


def rows():
    """Bound each median separately, including the mean of the weekly middle pair."""
    for frequency, expected in (("daily", 25), ("weekly", 28)):
        group = []
        for case, matrix in measures(weekly=frequency == "weekly"):
            if case["verdict"] != "pass":
                values = certify(case, matrix)
                group.append(values)
                yield (frequency, case["year"], case["tenor"]), values
        if len(group) != expected:
            raise ArithmeticError("Unexpected failure count")
        yield (
            (frequency, "median", ""),
            [tuple(median(bounds) for bounds in zip(*column)) for column in zip(*group)],
        )


def decimal(n, digits):
    unit = 10**digits
    return f"{n // unit}.{n % unit:0{digits}d}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv", action="store_true", help="show outward bounds for each case and median"
    )
    args = parser.parse_args()
    table = list(rows())
    for key, values in table:
        for lo, hi in values:
            if hi - lo > F(1, 10**6) or round(lo * 10**4) != round(hi * 10**4):
                raise ArithmeticError(f"Insufficient precision for {key}")
    out = csv.writer(sys.stdout, lineterminator="\n")
    if args.csv:
        labels = ["keep_bp2", "minimum_bp2", "saving_pct"]
        out.writerow(
            ["frequency", "year", "tenor"] + [f"{s}_{k}" for s in labels for k in ("lo", "hi")]
        )
        for key, values in table:
            out.writerow(
                [*key]
                + [
                    decimal(f(q * 10**10), 10)
                    for interval in values
                    for q, f in zip(interval, (floor, ceil))
                ]
            )
    else:
        print("Incompatible substitutions only (25 daily, 28 weekly). Year is the base year.")
        print("Reference movement preserves correlations. Each column has its own median.")
        print("Frequency  Year    Term   Keep (bp²)   Minimum (bp²)   Saving (%)")
        for (freq, year, term), values in table:
            if year == "median" or (year, term) == (2023, "10Y"):
                result = [decimal(round(lo * 10**4), 4) for lo, _ in values]
                print(f"{freq:10} {str(year):7} {term:4}", *(f"{s:>13}" for s in result))


if __name__ == "__main__":
    main()
