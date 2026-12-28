"""Compare fresh numerical decisions with the tables. Run certify.py to reprove bounds."""

import csv
import math
from pathlib import Path
from statistics import median

from cap import capped_rows
from repairs import rows

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["frequency"], str(r["year"]), r["tenor"]


def check(replay, name):
    result = {}
    for row, saved in zip(replay, read(name), strict=True):
        k = key(row)
        if key(saved) != k or k in result or set(row) != {f for f, v in saved.items() if v}:
            raise ValueError(f"{name}: unexpected row {k}")
        for field, value in row.items():
            if isinstance(value, str):
                ok = value == saved[field]
            else:
                # Include branch checks, but allow the solver residuals to differ slightly.
                ok = math.isclose(value, float(saved[field]), abs_tol=1e-7, rel_tol=1e-8)
            if not ok:
                raise ArithmeticError(f"{name} {k} {field}: got {value}, expected {saved[field]}")
        result[k] = row
    return result


def main():
    cases = check(rows(), "comparisons.csv")
    caps = check(capped_rows(), "cap.csv")
    if len(cases) != 72 or set(caps) != {k for k, r in cases.items() if r["verdict"] != "pass"}:
        raise ValueError("Wrong set of cases")
    metrics = {}
    for k, r in caps.items():
        keep, move = r["keep_move"], r["cap_move"]
        if not cases[k]["lower_condition"] > r["cap"] or not move < cases[k]["both_move"] < keep:
            raise ArithmeticError(f"Check the comparison for {k}")
        metrics[k] = (keep, move, 100 * (1 - move / keep))
    for frequency in ("daily", "weekly"):
        pairs = [(k, r) for k, r in caps.items() if k[0] == frequency]
        values = zip(*(metrics[k] for k, _ in pairs), strict=True)
        summary = tuple(median(v) for v in values)
        metrics[frequency, "median", ""] = summary
        fixed = median(100 * (1 - cases[k]["both_move"] / r["keep_move"]) for k, r in pairs)
        print(
            f"{frequency}, {len(pairs)} failures. Median reduction in movement "
            f"with both bounds {fixed:.2f}%, with the ratio cap {summary[2]:.2f}%."
        )
    for row in read("intervals.csv"):
        for label, value in zip(
            ("keep_bp2", "minimum_bp2", "saving_pct"), metrics.pop(key(row)), strict=True
        ):
            lo, hi = float(row[label + "_lo"]), float(row[label + "_hi"])
            if not 0 < lo <= hi <= lo + 1e-6 or not lo - 1e-7 <= value <= hi + 1e-7:
                raise ArithmeticError(f"{key(row)}: check {label} against the certificate")
    if metrics:
        raise ValueError("Missing published intervals")
    print("The computed results agree with the tables.")


if __name__ == "__main__":
    main()
