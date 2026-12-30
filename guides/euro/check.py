"""Recalculate the euro loss study with decimal arithmetic and Python 3.10+.

The rates in losses.html come from the European Central Bank. This
program calculates the changes, thresholds and decisions. It does not
connect to the internet or require a pricing library.
"""

import argparse
import csv
import hashlib
import io
import math
import re
from collections import Counter
from decimal import Decimal as D
from decimal import localcontext
from pathlib import Path
from zipfile import ZipFile

START, END = "2021-01-13", "2025-12-31"
DIGEST = "1568831b5b63b5df28187b8da10099b74c2abb9e3d65b45b5413b23a08f4dee9"
QUANTILE = D("2.32634787404084076763718923688837681125459")
N = 250


def validate(rows):
    """Compare ordered USD rates, ignoring unrelated currencies or later dates."""
    canonical = "".join(f"{day},{price}\n" for day, price in rows)
    if hashlib.sha256(canonical.encode()).hexdigest() != DIGEST:
        raise ValueError(
            "The selected rates have changed. Check dates, dollar values "
            "and decimal formatting against the ECB archive."
        )
    return rows


def embedded(path):
    document = path.read_text(encoding="utf-8")
    match = re.search(r'<script type="text/plain" id="rates">\s*(.*?)</script>',
                      document, re.DOTALL)
    if match is None:
        raise ValueError(f"Missing reference rates in {path}")
    rows = csv.reader(io.StringIO(match.group(1)))
    return validate([(day, D(price)) for day, price in rows])


def ecb(path):
    with ZipFile(path) as archive:
        with archive.open("eurofxref-hist.csv") as raw:
            rows = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig"))
            return validate(sorted(
                (row["Date"], D(row["USD"])) for row in rows
                if START <= row["Date"] <= END
            ))


def moments(losses):
    n = len(losses)
    mean = sum(losses) / n
    variance = sum((x - mean) ** 2 for x in losses) / (n - 1)
    return mean, variance.sqrt()


def limit(losses):
    mean, sd = moments(losses)
    return mean + QUANTILE * sd


def forecasts(returns):
    """Use losses throughout. A positive return is a negative loss."""
    losses = [-r for _, r in returns]
    # The shifted decision is equivalent to a stricter comparison against
    # the common 249 losses. The shifted threshold itself is different.
    scale = (D(N - 1) / N) ** 2 - QUANTILE**2 / N
    cutoff = QUANTILE * (D(N - 2) / (N - 1) / scale).sqrt()
    for i in range(N, len(losses)):
        day, ret = returns[i]
        observed = losses[i]
        prior = limit(losses[i - N:i])
        mean, sd = moments(losses[i - N + 1:i])
        common = mean + QUANTILE * sd
        shifted = limit(losses[i - N + 1:i + 1])
        if (observed > shifted) != (observed > mean + cutoff * sd):
            raise ArithmeticError(f"Disagreement on the shifted window for {day}")
        yield {
            "session": i,
            "date": day,
            "ret": ret,
            "loss": observed,
            "var": prior,
            "breach": int(observed > prior),
            "prior_249": common,
            "including_today": shifted,
        }


def compare(rows, path):
    """Check a dated daily.csv from Quant Pricer or the offline study."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        names = {"session", "date", "ret", "loss", "var", "breach"}
        if not names.issubset(fields) or len(fields) != len(set(fields)) or "" in fields:
            raise ValueError("Use the dated daily report with one column per field")
        points = list(reader)
    if len(points) != len(rows):
        raise ValueError(f"Expected {len(rows)} forecasts, received {len(points)}")
    for expected, actual in zip(rows, points):
        if None in actual or any(value is None for value in actual.values()):
            raise ValueError(f"Unexpected field count for {expected['date']}")
        for field in ("date", "session", "breach"):
            if actual[field] != str(expected[field]):
                raise ValueError(f"Different {field} for {expected['date']}")
        for field in ("ret", "loss", "var", "prior_249", "including_today"):
            if field in fields and not math.isclose(
                float(expected[field]), float(actual[field]), abs_tol=5e-15, rel_tol=0
            ):
                raise ValueError(f"Different {field} for {expected['date']}")


def summarize(rows):
    days = Counter(row["date"][:4] for row in rows)
    hits = [row for row in rows if row["breach"]]
    print(f"{len(hits)} of {len(rows)} losses exceeded the prior threshold.")
    for year, n in days.items():
        print(year, sum(r["date"].startswith(year) for r in hits), "of", n)
    for key in ("prior_249", "including_today"):
        count = sum(r["loss"] > r[key] for r in rows)
        changed = [r["date"] for r in rows if (r["loss"] > r[key]) != r["breach"]]
        print(key, count, "breaches. Changed dates:", ", ".join(changed) or "none")
    for name, choose in (("Smallest gap", min), ("Largest gap", max)):
        row = choose(hits, key=lambda r: r["loss"] - r["var"])
        print(f"{name} on {row['date']}, loss {row['loss']:.4%}, "
              f"forecast {row['var']:.4%}, shifted {row['including_today']:.4%}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Check the ECB historical ZIP")
    parser.add_argument("--compare", type=Path, help="Check a dated daily report")
    parser.add_argument("--returns", type=Path, help="Write a new returns CSV")
    args = parser.parse_args()
    with localcontext() as context:
        context.prec = 42
        rates = embedded(Path(__file__).with_name("losses.html"))
        if args.archive:
            if ecb(args.archive) != rates:
                raise ValueError("ECB archive and local rates differ")
            print("All selected rates agree with the ECB archive.")
        returns = [(day, new / old - 1)
                   for (_, old), (day, new) in zip(rates, rates[1:])]
        rows = list(forecasts(returns))
        summarize(rows)
        if args.compare:
            compare(rows, args.compare)
            print("All dated forecasts and decisions agree.")
        if args.returns:
            with args.returns.open("x", encoding="ascii", newline="") as out:
                out.write("date,ret\n")
                for day, ret in returns:
                    out.write(f"{day},{float(ret):.17g}\n")


if __name__ == "__main__":
    main()
