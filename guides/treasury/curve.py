"""Compare two Treasury slopes on each publication date from 2022 through 2025.

Save this file and treasury.csv together. Run python3 curve.py for the published
snapshot, or python3 curve.py --fetch to check it against the Treasury XML feed.
Python 3.10 or newer. No extra packages. --fetch never overwrites the snapshot.

Data: https://catalog.data.gov/dataset/interest-rate-statistics-daily-treasury-yield-curve-rates
Method: https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology
Prepared with Codex for mateobodon.com. These are fitted par yields, in percent.
"""

import argparse
import csv
import hashlib
from datetime import date
from decimal import Decimal
from itertools import groupby
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree

URL = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
    "?data=daily_treasury_yield_curve&field_tdr_date_value={}"
)
YEARS = range(2022, 2026)
TERMS = ("1M", "2M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y")
SNAPSHOT = Path(__file__).with_name("treasury.csv")


def bp(percent):
    x = Decimal(percent) * 100
    if not x.is_finite() or x != int(x):
        raise ValueError(f"Expected a whole number of basis points, found {percent}%")
    return int(x)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        rows = csv.reader(f)
        if next(rows) != ["date", *TERMS]:
            raise ValueError("Unexpected column names")
        for d, *rates in rows:
            yield date.fromisoformat(d), tuple(map(bp, rates))


def treasury_xml(payload, year):
    for p in ElementTree.fromstring(payload).iterfind(".//{*}properties"):
        d = date.fromisoformat(p.findtext("{*}NEW_DATE")[:10])
        if d.year != year:
            raise ValueError(f"Unexpected date {d} for {year}")
        values = []
        for t in TERMS:
            term = t[:-1] + ("MONTH" if t[-1] == "M" else "YEAR")
            value = p.findtext("{*}BC_" + term)
            if not value:
                raise ValueError(f"Missing {t} on {d}")
            values.append(bp(value))
        yield d, tuple(values)


def validate(rows):
    out = {}
    for d, rates in rows:
        if (
            d in out
            or d.weekday() > 4
            or d.year not in YEARS
            or len(rates) != len(TERMS)
        ):
            raise ValueError(f"Invalid or repeated observation on {d}")
        out[d] = rates
    if {d.year for d in out} != set(YEARS):
        raise ValueError("Expected a file for each year, 2022–25")
    return dict(sorted(out.items()))


def fetch():
    for year in YEARS:
        with urlopen(URL.format(year), timeout=40) as response:
            yield from treasury_xml(response.read(), year)


def slopes(rates):
    y = dict(zip(TERMS, rates))
    return y["10Y"] - y["2Y"], y["10Y"] - y["3M"]


def opposite(a, b, margin=0):
    return a * b < 0 and min(abs(a), abs(b)) >= margin


def report(curves):
    pairs = {d: slopes(values) for d, values in curves.items()}
    print("Spreads in basis points: 10Y minus 2Y, 10Y minus 3M")
    print("Period  Dates   -/+   +/-   -/-   +/+   Flat*   Split   >=5  >=10  >=25")
    for year in [*YEARS, "All"]:
        rows = [
            (a, b) for d, (a, b) in pairs.items() if year == "All" or year == d.year
        ]
        counts = [
            len(rows),
            sum(a < 0 < b for a, b in rows),
            sum(b < 0 < a for a, b in rows),
            sum(max(a, b) < 0 for a, b in rows),
            sum(min(a, b) > 0 for a, b in rows),
            sum(a * b == 0 for a, b in rows),
        ]
        counts += [sum(opposite(a, b, m) for a, b in rows) for m in (0, 5, 10, 25)]
        print(
            f"{year!s:6} {counts[0]:6}"
            + "".join(f"{v:6}" for v in counts[1:5])
            + f"{counts[5]:8}{counts[6]:8}"
            + "".join(f"{v:6}" for v in counts[7:])
        )
    print("* At least one spread is zero. Split requires strictly opposite signs.")
    print("The last three columns require both magnitudes to meet the threshold.")
    one = [d for d, (a, b) in pairs.items() if (a < 0) != (b < 0)]
    tied = [d for d in one if 0 in pairs[d]]
    print(f"Exactly one negative spread on {len(one)} dates.")
    if tied:
        print("One spread was negative and the other was zero on", ", ".join(map(str, tied)))
    print("\nConsecutive publications with opposite signs:")
    for split, dates in groupby(pairs, key=lambda d: opposite(*pairs[d])):
        if split:
            block = list(dates)
            if len(block) == 1:
                print(block[0], "(1 date)")
            else:
                print(block[0], "through", block[-1], f"({len(block)} dates)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fetch", action="store_true", help="compare current Treasury XML to snapshot"
    )
    args = parser.parse_args()
    curves = validate(read_csv(SNAPSHOT))
    print("treasury.csv SHA-256", hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest())
    if args.fetch:
        latest = validate(fetch())
        diff = [
            d
            for d in sorted(curves.keys() | latest.keys())
            if curves.get(d) != latest.get(d)
        ]
        if diff:
            raise SystemExit(
                f"Check the vintage. {len(diff)} dates differ, starting with {diff[0]}."
            )
        print(f"Matched all {len(curves)} dates and {len(TERMS)} maturities.")
    report(curves)


if __name__ == "__main__":
    main()
