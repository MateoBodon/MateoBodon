"""Nearest cross terms with a spectral condition cap. Scoped to the published failures."""

from __future__ import annotations

import sys
from dataclasses import dataclass

import numpy as np

from bounds import MATURITIES, measures
from repairs import _axis_projection, assemble, separate, write_table


@dataclass
class Certificate:
    x: np.ndarray
    scale: float
    active: str
    lower_dual: np.ndarray
    upper_dual: np.ndarray


def nearest_at_cap(C, b, t, ratio):
    """Return a primal solution and dual matrices of the two semidefinite constraints.

    This replay requires a simple spectrum, c_min < t < c_max, and strict slack
    between the possible scales. The submitted cross terms are infeasible.
    """
    if (
        C.shape != (b.size, b.size)
        or b.ndim != 1
        or not np.array_equal(C, C.T)
        or not np.isfinite(C).all()
        or not np.isfinite(b).all()
    ):
        raise ValueError("Expected a finite symmetric block and a matching vector")
    c, U = np.linalg.eigh(C)
    z = U.T @ b
    if (
        c[0] <= 0
        or not c[0] < t < c[-1]
        or ratio * c[0] <= c[-1]
        or np.any(np.diff(c) <= 0)
        or not np.isfinite(ratio)
    ):
        raise ValueError("Input outside the scope of this replay")
    if np.linalg.eigvalsh(assemble(t, b, C))[0] >= 0:
        raise ValueError("This comparison is restricted to incompatible requests")
    span = ratio * c[0] - c[-1]

    def evaluate(s, tail):
        # s=0 means the upper endpoint touches C. tail=1−s=0 means the lower one does.
        # Compute the two gaps directly to avoid subtracting close eigenvalues.
        lo = c[0] - tail * span / ratio
        hi = c[-1] + s * span
        gl = c - c[0] + tail * span / ratio
        gu = c[-1] - c + s * span
        omit = 0 if tail == 0 else len(c) - 1 if s == 0 else None
        keep = np.ones(len(c), dtype=bool)
        if omit is not None:
            keep[omit] = False
        y = np.zeros_like(z)
        y[keep], alpha, beta = _axis_projection(z[keep], 1 / gl[keep], 1 / gu[keep], t - lo, hi - t)
        v, w = np.zeros(len(c) + 1), np.zeros(len(c) + 1)
        v[0] = w[0] = 1
        v[1:][keep] = -y[keep] / gl[keep]
        w[1:][keep] = y[keep] / gu[keep]
        A, B = alpha * (v @ v), ratio * beta * (w @ w)
        if omit is None:
            slope = (A - B) / (A + B)
            extra = 0.0
        else:
            # At a shared endpoint, the kernel accounts for the omitted component.
            # The corresponding dual matrix needs a nonnegative residual diagonal.
            dual = alpha if tail == 0 else beta
            required = B - A if tail == 0 else (A - B) / ratio
            if dual <= 0 or dual * required < z[omit] ** 2:
                return None, None
            extra = required - z[omit] ** 2 / dual
            if tail == 0:
                v[omit + 1] = -z[omit] / alpha
            else:
                w[omit + 1] = z[omit] / beta
            slope = 0.0
        v[1:] = U @ v[1:]
        w[1:] = U @ w[1:]
        P = (alpha / 2) * np.outer(v, v)
        Q = (beta / 2) * np.outer(w, w)
        if omit is not None:
            e = np.r_[0.0, U[:, omit]]
            add = (extra / 2) * np.outer(e, e)
            if tail == 0:
                P += add
            else:
                Q += add
        label = "lower_block" if tail == 0 else "upper_block" if s == 0 else "interior"
        return slope, Certificate(U @ y, lo, label, P, Q)

    for end in (1.0, 0.0):
        _, candidate = evaluate(end, 1 - end)
        if candidate is not None:
            return candidate

    # Work from the nearer end. In one case the gap from C's smallest
    # eigenvalue is roughly 5e-14, so computing 1-s can lose useful digits.
    middle, best = evaluate(0.5, 0.5)
    from_right = middle < 0
    size = abs(middle)
    left, right = 0.0, 0.5
    for _ in range(100):
        u = (left + right) / 2
        if u in (left, right) or size < 1e-11:
            break
        s, tail = (1 - u, u) if from_right else (u, 1 - u)
        slope, candidate = evaluate(s, tail)
        if abs(slope) < size:
            best, size = candidate, abs(slope)
        if (slope > 0) == from_right:
            left = u
        else:
            right = u
    if size >= 1e-7:
        raise ArithmeticError(f"Resolve the scale more accurately (imbalance {size:g})")
    return best


def check(C, b, t, ratio, fit):
    """Floating-point checks in the original basis. See certify.py for rational bounds."""
    x, scale = fit.x, fit.scale
    P, Q = fit.lower_dual, fit.upper_dual
    M = assemble(t, x, C)
    lo, hi = np.linalg.eigvalsh(M)[[0, -1]]
    violation = max(0.0, scale - lo, hi - ratio * scale)
    # Balance traces before evaluating the dual lower bound.
    mismatch = abs(np.trace(P) / (ratio * np.trace(Q)) - 1)
    Q = Q * (np.trace(P) / (ratio * np.trace(Q)))
    direction = 2 * (P - Q)[0, 1:]
    residual = np.linalg.norm(x - b - direction)
    objective = 0.5 * ((x - b) @ (x - b))
    bound = (
        np.sum((Q - P) * assemble(t, np.zeros_like(b), C))
        - b @ direction
        - 0.5 * (direction @ direction)
    )
    gap = abs(objective - bound) / max(1.0, objective)
    psd = min(np.linalg.eigvalsh(D)[0] / max(1.0, np.trace(D)) for D in (P, Q))
    if (
        not np.isfinite([lo, hi, psd, violation, mismatch, residual, gap]).all()
        or psd < -1e-10
        or violation > 1e-7
        or mismatch > 1e-6
        or residual > 1e-5 * max(1.0, np.linalg.norm(b))
        or gap > 1e-7
    ):
        raise ArithmeticError(f"Certificate failed: {psd} {violation} {mismatch} {residual} {gap}")
    return dict(violation=violation, imbalance=mismatch, stationarity=residual, dual_gap=gap)


def capped_rows():
    for freq in ("daily", "weekly"):
        for case, m in measures(weekly=(freq == "weekly")):
            if case["verdict"] == "pass":
                continue
            a, b, C, t = separate(case, m)
            keep = np.sqrt(t / a) * b
            h, H = np.linalg.eigvalsh(assemble(t, keep, C))[[0, -1]]
            fit = nearest_at_cap(C, b, t, H / h)
            diagnostics = check(C, b, t, H / h, fit)
            x = fit.x
            others = [maturity for maturity in MATURITIES if maturity != case["tenor"]]
            denominator = np.sqrt(t * np.diag(C))
            changes = np.abs(x - keep) / denominator
            i = int(np.argmax(changes))
            yield dict(
                frequency=freq,
                year=case["year"],
                tenor=case["tenor"],
                active=fit.active,
                scale=fit.scale,
                cap=H / h,
                keep_move=np.linalg.norm(keep - b),
                cap_move=np.linalg.norm(x - b),
                max_corr_change=changes[i],
                other_tenor=others[i],
                old_corr=keep[i] / denominator[i],
                new_corr=x[i] / denominator[i],
                **diagnostics,
            )


if __name__ == "__main__":
    write_table(
        capped_rows(), sys.stdout, scientific={"violation", "imbalance", "stationarity", "dual_gap"}
    )
