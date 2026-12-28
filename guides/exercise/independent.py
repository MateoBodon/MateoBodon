"""Reprice the tree by enumerating policies. Fit its puts by a rational LP.

This check uses the proposed fit and bounds only for comparisons. To rerun
from the guide directory, use python3 independent.py. No third-party packages.
"""

import hashlib
import json
import runpy
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
TARGET = HERE / "check.py"
D = F(16, 25)
M = F(625, 4)
ROOT = F(1600, 11)
MID = F(200, 3)
SW = F(1625, 2)


def must(test, *args):
    if not test:
        raise ArithmeticError(args)


def dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def policy_price(k):
    """Independently enumerate stop now and four one-step contingent policies."""
    k = F(k)

    def pay(s):
        return max(F(0), k - s)

    def value(s, stop):
        if stop:
            return F(4, 5) * pay(s)
        return D * (pay(F(s, 2)) + pay(2 * s)) / 2

    return max(
        [pay(100)]
        + [
            (value(50, i) + value(200, j)) / 2
            for i, j in product((False, True), repeat=2)
        ]
    )


def simplex(A, b, c):
    """Max c.x under Ax <= b, x >= 0. Bland pivots, exact primal and dual checks."""
    n, m = len(c), len(b)
    must(min(b) >= 0)
    a = [
        [F(v) for v in row] + [F(i == j) for j in range(m)] + [F(b[i])]
        for i, row in enumerate(A)
    ]
    obj = list(map(F, c)) + [F(0)] * (m + 1)
    bas = list(range(n, n + m))
    for niter in range(100):
        idx = next((i for i, v in enumerate(obj[:-1]) if v > 0), None)
        if idx is None:
            break
        _, _, p = min(
            (row[-1] / row[idx], bas[i], i) for i, row in enumerate(a) if row[idx] > 0
        )
        a[p] = [v / a[p][idx] for v in a[p]]
        bas[p] = idx
        for row in a + [obj]:
            if row is a[p] or not row[idx]:
                continue
            d = row[idx]
            for j, co in enumerate(a[p]):
                if co:
                    row[j] -= d * co
    else:
        raise ArithmeticError("pivot limit")
    x = [F(0)] * n
    for i, k in enumerate(bas):
        if k < n:
            x[k] = a[i][-1]
    y = [-v for v in obj[n : n + m]]
    must(min(x) >= 0 and min(y) >= 0)
    must(all(dot(r, x) <= t for r, t in zip(A, b, strict=True)))
    must(all(dot(col, y) >= t for col, t in zip(zip(*A), c, strict=True)))
    must(dot(c, x) == dot(b, y) == -obj[-1])
    return x, y, niter


def solve(u, strikes):
    """Atoms at 0, the observed strikes and u suffice by exact mean splitting."""
    ks = sorted(set(map(F, strikes)) - {F(0)})
    u = F(u)
    # Variables are mass at each tested strike and z = 100 - error.
    # Total mass and mean determine both endpoint masses. Requiring
    # these to be nonnegative gives the first two rows. z <= 100
    # means error >= 0. All initial slacks are nonnegative.
    A = [[u - s for s in ks] + [0], ks + [0], [0] * len(ks) + [1]]
    b = [u - M, M, 100]
    for k in ks:
        base = D * (1 - M / u) * k - policy_price(k)
        # The base law lives at 0 and u. Adding one unit of mass at s
        # displaces 1-s/u at 0 and s/u at u, preserving the mean.
        changes = [D * (max(0, k - s) - (1 - s / u) * k) for s in ks]
        for sign in (1, -1):
            A.append([sign * v for v in changes] + [1])
            b.append(100 - sign * base)
    x, y, pivots = simplex(A, b, [0] * len(ks) + [1])
    err = 100 - x[-1]
    weights = dict(zip(ks, x[:-1], strict=True))
    upper = (M - dot(ks, x[:-1])) / u
    weights[u] = upper
    weights[F(0)] = 1 - sum(weights.values())
    certify(weights, u, ks, err)
    return err, weights, pivots


def certify(w, u, ks, e):
    must(all(0 <= s <= u and a >= 0 for s, a in w.items()))
    must(sum(w.values()) == 1 and sum(s * a for s, a in w.items()) == M)
    differences = {
        k: D * sum(a * max(0, k - s) for s, a in w.items()) - policy_price(k)
        for k in ks
    }
    must(max(map(abs, differences.values())) == e, ks, u, e, differences)
    return differences


def campaign():
    start = hashlib.sha256(TARGET.read_bytes()).hexdigest()
    src = runpy.run_path(str(TARGET))
    rng = Random(17261)
    counts = Counter()
    bound = Counter()
    maxp = 0
    examples = []
    near = F(1, 10**14)
    caps = set(
        map(
            F,
            (
                400,
                401,
                550,
                799,
                800,
                811,
                812,
                813,
                900,
                1000,
                1200,
                2000,
                5000,
                10**6,
                10**12,
                10**26,
            ),
        )
    ) | {400 + near, SW - near, SW, SW + near, F(135275, 2)}
    cases = set()
    for u in caps:
        tail = 150 - F(3750) / (u + F(25, 2))
        dx = min(near, (150 - tail) / 10, abs(tail - ROOT) / 10 or near)
        for k in (
            125,
            125 + near,
            F(261, 2),
            140,
            F(14545, 100),
            F(14546, 100),
            ROOT - near,
            ROOT,
            ROOT + near,
            tail - dx,
            tail,
            tail + dx,
            150 - near,
            150,
        ):
            if 125 <= k <= 150:
                cases.add((u, F(k)))
    for _ in range(90):
        k = 125 + F(rng.randint(0, 10**6), 40000)
        u = 400 + F(rng.randint(0, 10**6), rng.choice((997, 100, 10)))
        cases.add((u, k))
    for u, k in sorted(cases):
        strikes = sorted({F(100), F(125), k, F(150)})
        e_lp, w, it = solve(u, strikes)
        maxp = max(maxp, it)
        e, a, z = src["fit"](u, k)
        must(e == e_lp, (u, k, e, e_lp))
        differences = certify(z, u, strikes, e)
        must(differences[a] == e and differences[150] == -e)
        must(src["verify"](u, k) == e)
        for j in strikes:
            must(src["put"](j) == policy_price(j))
        inf = min((k - 125) / 25, F(9, 50) * (150 - k))
        must(e > inf and src["limit"](k) == inf)
        counts["fourth_strike_LPs"] += 1
        bound["100" if a == 100 else "125" if a == 125 else "extra"] += 1
        if k == ROOT:
            knots = sorted(set((F(0), F(25), MID, F(100), F(125), ROOT, F(150))))
            all_e, v, its = solve(u, knots)
            maxp = max(maxp, its)
            must(all_e == e)
            certify(z, u, knots + [s for s in z if s <= 150], e)
            counts["whole_interval_LPs"] += 1
        if u > SW:
            tail = 150 - F(3750) / (u + F(25, 2))
            e3 = F(1350) / (2 * u - 275)
            must((e > e3) == (125 < k < tail), u, k, e, e3, tail)
            if k == tail:
                counts["second_switch_ties"] += 1
        if (u in (400, SW, 1000, 10**12) and k in (125, ROOT, F(149))) or (
            u == 1000 and k == 150 - F(3750) / (u + F(25, 2))
        ):
            examples.append(
                dict(
                    upper=str(u),
                    extra=str(k),
                    error=str(e),
                    active=str(a),
                    lp_law={str(s): str(p) for s, p in w.items() if p},
                )
            )
    for u, k in [(399, 125), (400, 124), (400, 151), (-100, 125)]:
        try:
            src["fit"](u, k)
        except ValueError:
            counts["invalid_inputs_rejected"] += 1
        else:
            raise ArithmeticError("invalid accepted", u, k)
    must(start == hashlib.sha256(TARGET.read_bytes()).hexdigest())
    print(
        json.dumps(
            dict(
                guide_sha256=start,
                counts=counts,
                active=bound,
                max_pivots=maxp,
                examples=examples,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    campaign()
