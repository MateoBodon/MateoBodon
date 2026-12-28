"""Compare ways of making one historical variance fit. Run with Python 3.11+ and NumPy."""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from math import sqrt

import numpy as np

from bounds import MATURITIES, SOURCE, measures


@dataclass
class Projection:
    cross: np.ndarray
    low_dual: float
    high_dual: float


def _boundary(residual):
    """First feasible multiplier, for a continuous nonincreasing residual."""
    if residual(0.0) <= 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(100):
        if residual(hi) <= 0:
            break
        hi *= 2
    else:
        raise ArithmeticError("No multiplier bracket")
    for _ in range(85):
        middle = (lo + hi) / 2
        if middle in (lo, hi):
            break
        if residual(middle) > 0:
            lo = middle
        else:
            hi = middle
    return hi


def project(C, b, t, low=0.0, high=None):
    """Project b with fixed t and C inside strict spectral bounds for the principal blocks.

    C must be real symmetric with low I < C < high I, and low < t < high.
    No upper constraint when high is None. These restrictions cover the published inputs.
    """
    C, b = np.asarray(C, dtype=float), np.asarray(b, dtype=float)
    if (
        b.ndim != 1
        or not b.size
        or C.shape != (b.size, b.size)
        or not np.array_equal(C, C.T)
        or not np.isfinite(C).all()
        or not np.isfinite(b).all()
    ):
        raise ValueError("Expected a nonempty finite vector and matching symmetric matrix")
    if not np.isfinite([low, t]).all() or low < 0 or t <= low:
        raise ValueError("Need a finite target above a nonnegative lower bound")
    c, Q = np.linalg.eigh(C)
    if low >= c[0] or (high is not None and (not np.isfinite(high) or high <= max(t, c[-1]))):
        raise ValueError("Each constrained endpoint must lie strictly outside both blocks")
    g = 1.0 / (c - low)
    k = np.zeros_like(g) if high is None else 1.0 / (high - c)
    x, alpha, beta = _axis_projection(Q.T @ b, g, k, t - low, None if high is None else high - t)
    if alpha == beta == 0.0:
        return Projection(b.copy(), alpha, beta)
    return Projection(Q @ x, alpha, beta)


def _axis_projection(z, g, k, lower_radius2, upper_radius2):
    """Euclidean projection on one or two diagonal ellipsoids; return dual multipliers."""

    def lower(beta):
        scale = 1.0 + beta * k

        def excess(alpha):
            x = z / (scale + alpha * g)
            return g @ (x * x) - lower_radius2

        alpha = _boundary(excess)
        return z / (scale + alpha * g), alpha

    def upper_excess(beta):
        x, _ = lower(beta)
        return k @ (x * x) - upper_radius2

    beta = 0.0 if upper_radius2 is None else _boundary(upper_excess)
    x, alpha = lower(beta)
    return x, alpha, beta


def assemble(t, x, C):
    """Order the requested maturity first. All others keep their original order."""
    return np.block([[np.array([[t]]), x[None, :]], [x[:, None], C]])


def separate(case, matrix):
    i = MATURITIES.index(case["tenor"])
    others = np.arange(len(matrix)) != i
    M = np.asarray(matrix, dtype=float)
    return M[i, i], M[i, others], M[others][:, others], float(case["target"])


def compare(case, matrix):
    """All covariances in bp². Keep exact pass/fail labels from bounds.py."""
    a, b, C, t = separate(case, matrix)
    keep = sqrt(t / a) * b
    lo, hi = np.linalg.eigvalsh(assemble(t, keep, C))[[0, -1]]
    raw = np.linalg.eigvalsh(assemble(t, b, C))
    smallest = raw[0]
    bad = case["verdict"] != "pass"
    if abs(smallest) < 1e-9 or bad != bool(smallest < 0):
        raise ArithmeticError("Reconcile the exact classification with the eigensolver")
    ans = dict(
        frequency=case.get("frequency", "daily"),
        year=case["year"],
        tenor=case["tenor"],
        changes=case["changes"],
        following=case["following"],
        base=a,
        target=t,
        pair=float(case["pair"]),
        neighbor=case["neighbor"],
        floor=float(case["floor"]),
        verdict=case["verdict"],
        max_abs_corr=np.max(np.abs(b) / np.sqrt(t * np.diag(C))),
        min_eigen=smallest,
        shift=max(0.0, -smallest),
    )
    if not bad:
        return ans
    ans.update(h=lo, H=hi, keep_move=np.linalg.norm(keep - b), keep_condition=hi / lo)
    for name, low, high in [("psd", 0.0, None), ("lower", lo, None), ("both", lo, hi)]:
        fit = project(C, b, t, low, high)
        x = fit.cross
        ev = np.linalg.eigvalsh(assemble(t, x, C))
        if ev[0] < low - 1e-8 or (high is not None and ev[-1] > high + 1e-8):
            raise ArithmeticError("Projection failed a spectral bound")
        ans[name + "_move"] = np.linalg.norm(x - b)
        ans[name + "_corr_change"] = np.max(np.abs(x - keep) / np.sqrt(t * np.diag(C)))
        if low > 0:
            ans[name + "_condition"] = ev[-1] / ev[0]
    return ans


def rows():
    for freq in ("daily", "weekly"):
        for case, matrix in measures(SOURCE, weekly=(freq == "weekly")):
            yield compare({**case, "frequency": freq}, matrix)


def write_table(records, file, scientific=()):
    records = list(records)
    cols = list(dict.fromkeys(k for row in records for k in row))
    writer = csv.DictWriter(file, fieldnames=cols, lineterminator="\n")
    writer.writeheader()
    for row in records:
        writer.writerow(
            {
                k: format(v, ".6e" if k in scientific else ".10f")
                if isinstance(v, (float, np.floating))
                else v
                for k, v in row.items()
            }
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--csv", action="store_true", help="write all cases, blank repair fields for passes"
    )
    args = p.parse_args()
    results = list(rows())
    if args.csv:
        write_table(results, sys.stdout)
    else:
        for freq in ("daily", "weekly"):
            group = [r for r in results if r["frequency"] == freq]
            failed = [r for r in group if r["verdict"] != "pass"]
            print(f"{freq}: {len(failed)} of {len(group)} incompatible")
            print("Euclidean change to the cross-covariances (bp²). Repairs on failures only.")
            print("Years        Term     Keep corr.    PSD only    Min eig.    Both ends")
            for r in failed:
                print(
                    f"{r['year']} → {r['year'] + 1}  {r['tenor']:>4}",
                    " ".join(f"{r[m + '_move']:11.4f}" for m in ("keep", "psd", "lower", "both")),
                )
