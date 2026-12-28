"""Exact certificates on the published Treasury rates. Standard library, no floating-point decisions."""

from fractions import Fraction
from itertools import combinations
from math import gcd, lcm

from bounds import MATURITIES, inverse_diagonal, measures


def subset_floors(case, matrix, size):
    """Minimum feasible target in each affected submatrix of this size."""
    i = MATURITIES.index(case["tenor"])
    others = [j for j in range(len(matrix)) if j != i]
    for subset in combinations(others, size - 1):
        group = (i,) + subset
        submatrix = [[matrix[a][b] for b in group] for a in group]
        floor = case["base"] - 1 / inverse_diagonal(submatrix)[0]
        yield tuple(MATURITIES[j] for j in group), floor


def smallest_failure(case, matrix):
    """Untouched subsets are positive definite. Stop at the first size with a contradiction."""
    for size in range(2, len(matrix) + 1):
        count = failures = 0
        minimum = None
        for group, floor in subset_floors(case, matrix, size):
            margin = case["target"] - floor
            count += 1
            failures += margin < 0
            if minimum is None or margin < minimum[0]:
                minimum = (margin, group)
        yield size, failures, count, minimum
        if failures:
            return


def full_span(case, matrix):
    """Check that b, Cb, …, C^(p−1)b span the unchanged p-dimensional block.

    Clear denominators and divide columns by common factors. Neither changes rank.
    """
    i = MATURITIES.index(case["tenor"])
    js = [j for j in range(len(matrix)) if j != i]
    den = lcm(*(v.denominator for row in matrix for v in row))
    v = [int(matrix[i][j] * den) for j in js]
    C = [[int(matrix[j][k] * den) for k in js] for j in js]
    p = len(C)
    columns = []
    for step in range(p):
        factor = gcd(*v)
        if not factor:
            return False
        v = [z // factor for z in v]
        columns.append(v)
        if step + 1 < p:
            v = [sum(a * b for a, b in zip(row, v)) for row in C]
    # Integer elimination on the transpose of the Krylov matrix.
    for j in range(p):
        pivot = next((k for k in range(j, p) if columns[k][j]), None)
        if pivot is None:
            return False
        columns[j], columns[pivot] = columns[pivot], columns[j]
        for k in range(j + 1, p):
            a, b = columns[j][j], columns[k][j]
            line = [a * u - b * w for u, w in zip(columns[k], columns[j])]
            factor = gcd(*line)
            if not factor:
                return False
            columns[k] = [z // factor for z in line]
    return True


def contrast(case, matrix, weights):
    """Variance before and after a proposed change. Weights are keyed by maturity."""
    at = {MATURITIES.index(label): value for label, value in weights.items()}
    prior = sum(w * v * matrix[j][k] for j, w in at.items() for k, v in at.items())
    change = weights[case["tenor"]] ** 2 * (case["target"] - case["base"])
    return prior, prior + change


# Chosen after the failures were found, for transparent integer arithmetic.
CONTRASTS = {
    "1M": ({"1M": 3, "2M": -2, "3M": 1}, Fraction(-109903, 10292)),
    "2M": ({"1M": 1, "2M": -7, "3M": 2, "6M": 1}, Fraction(-89369, 30876)),
}


def verify():
    n = 0
    for freq in ("daily", "weekly"):
        for case, matrix in measures(weekly=(freq == "weekly")):
            if case["verdict"] == "pass":
                continue
            if not full_span(case, matrix):
                raise ArithmeticError("Check endpoint assumptions")
            n += 1
            if case["verdict"] != "joint":
                continue
            term = case["tenor"]
            print(freq, case["year"], term)
            for size, bad, total, (gap, group) in smallest_failure(case, matrix):
                print(
                    f"  size {size}: {bad}/{total} fail. Smallest margin {float(gap):.8f} bp²",
                    *group,
                )
            if freq == "daily":
                w, expected = CONTRASTS[term]
                before, after = contrast(case, matrix, w)
                if before <= 0 or after != expected:
                    raise ArithmeticError("The integer witness no longer agrees")
                print("  Contrast", w, "old", before, "proposed", after, "bp²")
    print("Full active span on", n, "incompatible requests.")


if __name__ == "__main__":
    verify()
