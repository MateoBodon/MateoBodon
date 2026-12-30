"""Count large rises in the published Treasury par yields, in basis points.

Run python3 counts.py in this folder with ../treasury.csv from the repository.
Python 3.10+, standard library only. All calculations are offline.
"""

import argparse
import csv
from collections import Counter
from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
import json
from math import comb
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "treasury.csv"
SHA = "6925f7955a62fb602391e6966d39a341991f5017765df510e15a8217efd885ad"
YEARS = (2022, 2023, 2024, 2025)
TERMS = ("1M", "2M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y")


def basis_points(value):
    result = Decimal(value) * 100
    if not result.is_finite() or result != int(result):
        raise ValueError(f"Expected an exact number of basis points, got {value}")
    return int(result)


def observations(path=SOURCE):
    """Read the frozen file without rounding a difference of two floats."""
    # A checkout may translate LF to CRLF. The content must still match.
    if sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != SHA:
        raise ValueError("Use the original 2022–25 Treasury CSV supplied with the guide.")
    with path.open(newline="", encoding="utf-8") as f:
        rows = csv.reader(f)
        if next(rows) != ["date", *TERMS]:
            raise ValueError("Unexpected maturities")
        result = [(date.fromisoformat(d), tuple(map(basis_points, row))) for d, *row in rows]
    if any(d >= e for (d, _), (e, _) in pairwise(result)):
        raise ValueError("Dates must be strictly increasing")
    if any(len(v) != len(TERMS) or d.year not in YEARS for d, v in result):
        raise ValueError("Incomplete panel or unexpected year")
    return result


def changes(data, crossing=False):
    """Date each difference by its second observation. Optionally span New Year."""
    result = {year: {term: [] for term in TERMS} for year in YEARS}
    for (d, left), (e, right) in pairwise(data):
        if crossing or d.year == e.year:
            for j, term in enumerate(TERMS):
                result[e.year][term].append((right[j] - left[j], e.isoformat()))
    return result


def choose(n, r):
    return comb(n, r) if 0 <= r <= n else 0


def count_law(pool, m, k):
    """Count all choices of m earlier labels by the number of strict exceedances.

    If the later count is x, the earlier cutoff must be the pooled (x+k)th
    largest value. H values are higher and T tie it. Exactly H-x of the
    higher values and at least k-(H-x) ties must receive earlier labels.
    Positions with the same value are still distinct observations.
    """
    N = len(pool)
    if not 1 <= k <= m < N:
        raise ValueError("Require 1 <= rank <= earlier size < pooled size")
    counts = Counter(pool)
    blocks = {}
    H = 0
    for value in sorted(counts, reverse=True):
        blocks[value] = H, counts[value]
        H += counts[value]
    ordered = sorted(pool, reverse=True)
    weights = []
    for x in range(N - m + 1):
        H, T = blocks[ordered[x + k - 1]]
        u = H - x
        if u < 0:
            weights.append(0)
            continue
        # First choose the earlier labels above the threshold. Among the
        # remaining choices, subtract those with too few labels in the tie.
        too_few = sum(choose(T, j) * choose(N - H - T, m - u - j) for j in range(k - u))
        weights.append(comb(H, u) * (comb(N - H, m - u) - too_few))
    if sum(weights) != comb(N, m) or min(weights) < 0:
        raise ArithmeticError("Inconsistent assignment counts")
    return weights


def distinct_law(m, n, k):
    """Reference counts when all m+n changes differ."""
    if n < 1 or not 1 <= k <= m:
        raise ValueError("Expected two nonempty years and an available rank")
    return [comb(x + k - 1, k - 1) * comb(m + n - x - k, m - k) for x in range(n + 1)]


def tail(weights, x):
    """Inclusive upper tail for the number strictly above the cutoff."""
    if not 0 <= x < len(weights):
        raise ValueError("Count outside the possible sample size")
    return Fraction(sum(weights[x:]), sum(weights))


def by_size(moves):
    return sorted(moves, key=lambda row: (-row[0], row[1]))


def compare(old, new, k):
    """Fit once, then keep the earlier cutoff fixed for the entire following year."""
    if not 1 <= k <= len(old) or not new:
        raise ValueError("Insufficient observations")
    threshold = by_size(old)[k - 1][0]
    above = sorted(d for x, d in new if x > threshold)
    equal = sorted(d for x, d in new if x == threshold)
    return threshold, above, equal


def rows(panel):
    for year in YEARS[1:]:
        for term in TERMS:
            old, new = panel[year-1][term], panel[year][term]
            m = len(old)
            # Nearest-rank 99th percentile, then the marginal 99% coverage rule.
            for rule, k in (("percentile", m // 100 + 1), ("coverage", (m + 1) // 100)):
                threshold, above, equal = compare(old, new, k)
                yield year, term, old, new, rule, k, threshold, above, equal


def table(panel, out):
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["earlier", "later", "maturity", "m", "n", "rule", "rank_from_top",
                     "cutoff_bp", "above", "equal", "dates_above", "dates_equal"])
    for year, term, old, new, rule, k, threshold, above, equal in rows(panel):
        writer.writerow([year - 1, year, term, len(old), len(new), rule, k, threshold,
                         len(above), len(equal), " ".join(above), " ".join(equal)])


def report(panel):
    dates = {"percentile": [], "coverage": [], "inclusive": []}
    changes_in_cutoff = changes_in_count = total = 0
    print("Later year   Term   Third highest (bp)   Above  Equal      Second highest (bp)   Above")
    for year, term, old, new, rule, k, threshold, above, equal in rows(panel):
        dates[rule].extend(above)
        if rule == "percentile":
            dates["inclusive"].extend(above + equal)
            total += len(new)
            previous = threshold, len(above)
            print(f"{year:>10}   {term:>4}   {threshold:>18}   {len(above):>5}  {len(equal):>5}", end="")
        else:
            changes_in_cutoff += previous[0] != threshold
            changes_in_count += previous[1] != len(above)
            print(f"    {threshold:>21}   {len(above):>5}")
    print(f"\n{total:,} changes across maturities in the three later years")
    for name, selected in dates.items():
        print(f"{name:>10}    {len(selected):>2} moves on {len(set(selected))} dates")
    print(f"Changing rank changes {changes_in_cutoff} cutoffs and {changes_in_count} strict counts.")


def reference(panel, year, term, rank):
    """Print a decimal rendering of exact assignment probabilities."""
    old, new = panel[year - 1][term], panel[year][term]
    m, n = len(old), len(new)
    threshold, above, equal = compare(old, new, rank)
    combined = [x for x, _ in old + new]
    weights = count_law(combined, m, rank)
    distinct = distinct_law(m, n, rank)
    ordered = sorted(combined, reverse=True)
    print(f"{year - 1} to {year}, {term}, rank {rank} from the top, cutoff {threshold} bp")
    print("Above:", *(above or ["none"]))
    print("Equal:", *(equal or ["none"]))
    print("Count     Possible     P(exactly)     P(at least)     P(at least), distinct")
    denominator = sum(weights)
    for i, mass in enumerate(weights):
        possible = i == 0 or ordered[i - 1] > ordered[i + rank - 1]
        if possible != (mass > 0):
            raise ArithmeticError("Support test and mass disagree")
        print(f"{i:>5}     {('yes' if possible else 'no'):>8}     {mass / denominator:12.6g}"
              f"     {float(tail(weights, i)):12.6g}     {float(tail(distinct, i)):12.6g}")


def chart_data(panel):
    """Keep the top dates for the chart and the full histogram for the rank proof."""
    result = {}
    for year, term, old, new, rule, k, threshold, above, equal in rows(panel):
        if rule != "percentile":
            continue
        def shown(records):
            dates = by_size(records)
            floor = min(threshold, dates[2][0])
            return [[x, d] for x, d in dates if x >= floor]

        pooled = Counter(x for x, _ in old + new)
        result[f"{term}-{year}"] = {
            "m": len(old), "n": len(new), "earlier": shown(old), "later": shown(new),
            "groups": [[v, pooled[v]] for v in sorted(pooled, reverse=True)],
        }
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    action = ap.add_mutually_exclusive_group()
    action.add_argument("--csv", action="store_true", help="print both rules, including dates, as CSV")
    action.add_argument("--check", action="store_true", help="check the offline chart inputs")
    action.add_argument("--chart-data", action="store_true", help="print the JSON used by the chart")
    action.add_argument("--law", choices=TERMS, help="inspect the exact assignment probabilities")
    ap.add_argument("--year", choices=YEARS[1:], type=int, help="later calendar year for --law")
    ap.add_argument("--rank", choices=[2, 3], type=int, help="cutoff rank from the top for --law")
    ap.add_argument("--include-boundary", action="store_true",
                    help="assign a change across years to its second publication date")
    args = ap.parse_args()
    if not args.law and (args.rank or args.year):
        ap.error("--year and --rank apply to --law only")
    if args.include_boundary and (args.check or args.chart_data):
        ap.error("The chart uses only changes within each year")
    panel = changes(observations(), args.include_boundary)
    if args.csv:
        table(panel, sys.stdout)
    elif args.law:
        reference(panel, args.year or 2024, args.law, args.rank or 3)
    elif args.chart_data:
        print(json.dumps(chart_data(panel), separators=(",", ":")))
    elif args.check:
        page = (HERE / "changes.html").read_text(encoding="utf-8")
        start = '<script id="moves" type="application/json">'
        if page.count(start) != 1 or json.loads(page.split(start)[1].split("</script>")[0]) != chart_data(panel):
            raise SystemExit("Chart inputs differ from the Treasury file")
        print("All dates, changes, sample sizes and pooled frequencies match the source.")
    else:
        report(panel)


if __name__ == "__main__":
    main()
