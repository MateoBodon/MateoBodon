"""Recalculate the euro loss study from European Central Bank reference rates.

With no options, check how moving the forecast date changes the breach
count in 2022–25. Use --scores to compare volatility windows over the
longer history. Python 3.10+ runs both checks offline. Use --limits to compare
all dated cutoffs. The --intervals and --order checks require NumPy.
"""

import argparse
import csv
import hashlib
import io
import json
import math
import re
from collections import Counter
from decimal import Decimal as D
from decimal import localcontext
from itertools import groupby
from pathlib import Path
from typing import NamedTuple
from zipfile import BadZipFile, ZipFile

START, END = "1999-01-04", "2026-12-29"
DIGEST = "18d1b437401969bb51972e4ac2235013b94821fa508ee1db8ba7bbb90f7bc8ce"
TIMING_START, TIMING_END = "2021-01-13", "2025-12-31"
QUANTILE = D("2.32634787404084076763718923688837681125459")
N = 250


def validate(rows):
    """Check the dated dollar series before making any calculations."""
    canonical = "".join(f"{day},{price}\n" for day, price in rows)
    if len(rows) != 7167 or hashlib.sha256(canonical.encode()).hexdigest() != DIGEST:
        raise ValueError(
            "Expected the 7,167 published rates from 1999-01-04 to 2026-12-29. "
            "Check missing dates, revised values and decimal formatting."
        )
    return [(day, D(price)) for day, price in rows]


def embedded(path):
    document = path.read_text(encoding="utf-8")
    matches = re.findall(r'<script type="text/plain" id="rates">(.*?)</script>',
                         document, re.DOTALL)
    if len(matches) != 1:
        raise ValueError(f"Expected one reference rate table in {path}")
    rows = list(csv.reader(io.StringIO(matches[0].strip()), strict=True))
    if any(len(row) != 2 for row in rows):
        raise ValueError("Each rate must have a date and a dollar value")
    return validate(rows)


def ecb(path):
    """Allow newer releases and other currencies outside the fixed series."""
    name = "eurofxref-hist.csv"
    with ZipFile(path) as archive:
        if archive.namelist().count(name) != 1:
            raise ValueError(f"Expected one {name} in {path}")
        with archive.open(name) as raw:
            rows = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig"), strict=True)
            fields = rows.fieldnames or []
            if fields.count("Date") != 1 or fields.count("USD") != 1:
                raise ValueError("Expected one Date column and one USD column")
            selected = []
            for row in rows:
                day = row["Date"]
                if not day:
                    raise ValueError("Missing date in the ECB archive")
                if START <= day <= END:
                    if not row["USD"]:
                        raise ValueError(f"Missing dollar rate for {day}")
                    selected.append((day, row["USD"]))
            return validate(sorted(selected))


def changes(rates):
    """Each pair of published rates contributes one simple return."""
    return [(day, new / old - 1)
            for (_, old), (day, new) in zip(rates, rates[1:])]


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


# Keep the 250-day mean fixed in the primary comparison. Both models use
# the same normal quantile, at the precision specified for the window study.
Z = D("2.3263478740408408")
LABELS = ("Mean250 SD250", "Mean250 SD63", "Zero SD250", "Zero SD63",
          "Rank 248", "Rank 249")
PERIODS = (("2000-20", 2000, 2020), ("2021", 2021, 2021),
           ("2022-25", 2022, 2025), ("2026*", 2026, 2026))


class Measure(NamedTuple):
    breaches: int
    threshold: D
    excess: D
    score: D


def evaluate(loss, threshold):
    """Score one forecast. Losses, thresholds and scores are in basis points."""
    gap = loss - threshold
    excess = max(gap, D(0))
    score = D("0.99") * gap if gap > 0 else D("-0.01") * gap
    if abs(score - (excess - gap / 100)) > D("1e-32"):
        raise ArithmeticError("The quantile score does not reconcile")
    return Measure(int(gap > 0), threshold, excess, score)


def scored_days(returns):
    losses = [-10000 * r for _, r in returns]
    for i in range(N, len(losses)):
        day = returns[i][0]
        if day < "2000-01-01":
            continue

        # Python slices stop just before i. Even the short standard deviation
        # uses its own sample mean when measuring dispersion.
        prior = losses[i - N:i]
        mean, long_sd = moments(prior)
        _, short_sd = moments(prior[-63:])
        long, short = Z * long_sd, Z * short_sd
        ranked = sorted(prior)
        thresholds = (mean + long, mean + short, long, short, ranked[-3], ranked[-2])
        yield int(day[:4]), [evaluate(losses[i], q) for q in thresholds]


def averages(days):
    """Count breaches and average each measure over all forecast dates."""
    result = []
    for model in zip(*days):
        counts, thresholds, gaps, scores = zip(*model)
        n = len(model)
        result.append(Measure(sum(counts), sum(thresholds) / n,
                              sum(gaps) / n, sum(scores) / n))
    return result


def delta(measures, first=0):
    """A negative change means the 63-day estimate scored better."""
    return measures[first + 1].score - measures[first].score


def show_scores(by_year):
    annual = {year: averages(days) for year, days in by_year.items()}
    groups = {}
    print("Change in mean 99% quantile score in basis points, 63 days minus 250 days")
    print("Lower favors 63 days. Wins count full years with a lower score.")
    print(f"{'Period':<9} {'Dates':>5} {'250-day mean':>15} {'Wins':>7} "
          f"{'Zero mean':>15} {'Wins':>7}")
    for label, start, end in PERIODS:
        years = range(start, end + 1)
        days = [row for year in years for row in by_year[year]]
        model = averages(days)
        groups[label] = len(days), model
        line = f"{label:<9} {len(days):5d}"
        for first in (0, 2):
            wins = sum(delta(annual[year], first) < 0 for year in years)
            tally = f"{wins}/{len(years)}" if end < 2026 else "—"
            line += f" {delta(model, first):15.8f} {tally:>7}"
        print(line)
    print(f"* Through {END}. Each period weights forecast dates equally.\n")

    print("Thresholds, positive excess and scores are means in basis points.")
    print("Excess is zero on dates without a breach. Each normal model uses the")
    print("prior 250-day mean or zero and a sample standard deviation (SD)")
    print("from 250 or 63 prior losses. Rank 248 is the third largest of the")
    print("previous 250 losses. Rank 249 is the second largest.")
    print(f"{'Period':<9} {'Model':<14} {'Dates':>5} {'Breaches':>8} "
          f"{'Threshold':>14} {'Excess':>12} {'Score':>12}")

    def table(label, n, measures):
        for name, m in zip(LABELS, measures):
            print(f"{label:<9} {name:<14} {n:5d} {m.breaches:8d} "
                  f"{m.threshold:14.8f} {m.excess:12.8f} {m.score:12.8f}")

    for label, (n, measures) in groups.items():
        table(label, n, measures)
    for year, measures in annual.items():
        if year not in (2021, 2026):  # These already have their own rows above.
            table(str(year), len(by_year[year]), measures)


def chart(by_year):
    """Draw the annual change for the earlier period, in basis points."""
    bars = []
    for year in range(2000, 2021):
        change = float(delta(averages(by_year[year])))
        center = 68 + 18.8 * (year - 2000)
        height = abs(change) * 115
        top = 118 - height if change > 0 else 118
        color = "#144f94" if change < 0 else "#a23c1e"
        bars.append(
            f'<rect x="{center-7:.1f}" y="{top:.4f}" width="14" '
            f'height="{height:.4f}" fill="{color}">'
            f'<title>{year}: {change:+.6f} bp</title></rect>'
        )
        if year in (2000, 2004, 2008, 2012, 2015, 2020):
            bars.append(f'<text x="{center:.1f}" y="289">{year}</text>')
    grid = []
    for tick in range(-3, 2):
        y = 118 - tick * 46
        label = f"{tick * 0.4:+.1f}".replace("-", "−") if tick else "0"
        grid.append(
            f'<path d="M55 {y}H460" stroke="{"#728897" if tick == 0 else "#dbe4eb"}"/>'
            f'<text x="48" y="{y+6}" text-anchor="end">{label}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400"
 viewBox="0 0 480 300" role="img" aria-labelledby="title desc">
<title id="title">Change in the average daily score, in basis points</title>
<desc id="desc">The 63-day score minus the 250-day score. The greatest
reductions came in 2008 and 2015. The largest increase came in 2016.
Calculated from European Central Bank euro reference rates.</desc>
<rect width="480" height="300" fill="white"/>
<g font-family="system-ui,sans-serif" fill="#17364d" font-size="18">
<text x="12" y="24" font-size="20" font-weight="600">63-day score minus 250-day score (bp)</text>
<rect x="12" y="38" width="14" height="14" fill="#144f94"/>
<text x="33" y="52">63 days scored better</text>
<rect x="235" y="38" width="14" height="14" fill="#a23c1e"/>
<text x="256" y="52">250 days scored better</text>
{chr(10).join(grid)}
<g text-anchor="middle">
{chr(10).join(bars)}
</g>
</g>
</svg>
"""


def show_intervals(by_year):
    """Resample paired daily score differences, retaining runs of adjacent dates."""
    try:
        import numpy as np
    except ImportError as error:
        raise ValueError("--intervals requires NumPy 1.22 or later") from error

    if np.lib.NumpyVersion(np.__version__) < "1.22.0":
        raise ValueError("--intervals requires NumPy 1.22 or later")

    values = np.array([float(delta(day)) for year in range(2000, 2021)
                       for day in by_year[year]])
    n = len(values)
    print("\n2000–20 paired score changes in basis points, 63 days minus 250 days")
    print(f"{n} dates, mean {values.mean():.8f}. Each row resamples 10,000 paths.")
    print(f"{'Block days':>10} {'2.5%':>14} {'97.5%':>14}")
    for length in (63, 21, 250):
        full, tail = divmod(n, length)
        rng = np.random.Generator(np.random.PCG64(20261230))
        starts = rng.integers(0, n, size=(10000, full + int(tail > 0)))

        # Append the beginning to let a block wrap past the last date.
        # Sum each possible block once. Trim the last draw to exactly n dates.
        wrapped = np.concatenate((values, values[:length - 1]))
        blocks = np.lib.stride_tricks.sliding_window_view(wrapped, length)
        sums = blocks.sum(axis=1)
        total = np.zeros(len(starts))
        for column in starts[:, :full].T:
            total += sums[column]
        if tail:
            total += blocks[:, :tail].sum(axis=1)[starts[:, -1]]
        low, high = np.percentile(total / n, [2.5, 97.5], method="linear")
        print(f"{length:10d} {low:14.8f} {high:14.8f}")


# Prediction for one new normal loss with unknown mean and variance.
# Use the same 250 earlier returns as the original model.
PREDICTION = D("2.34609492500032")
DRAWS = 99_999


def normal_model_tail(multiplier):
    """Marginal miss probability for this 250-observation window.

    Divide a t(249) variate by sqrt(249) and write it as tan(theta).
    The angular density is proportional to cos(theta)**248. Integrate
    from theta to pi/2, reducing the even power by two at each step.
    """
    angle = math.atan(float(multiplier) / math.sqrt((N - 1) * (1 + 1 / N)))
    tail, total = math.pi / 2 - angle, math.pi
    edge = math.sin(angle) * math.cos(angle)
    for power in range(2, N, 2):
        tail = ((power - 1) * tail - edge) / power
        total *= (power - 1) / power
        edge *= math.cos(angle) ** 2
    return tail / total


def check_limits(returns, rows, filename):
    """Compare the prior, shifted and predictive limits on every scored date."""
    if abs(normal_model_tail(PREDICTION) - .01) > 1e-14:
        raise ArithmeticError("Unexpected prediction multiplier")
    p = normal_model_tail(QUANTILE)
    print(f"Independent normal losses: marginal miss rate {p:.6%}, "
          f"expected count {p * len(rows):.4f}.")
    losses = [-r for _, r in returns]
    table = []
    for row in rows:
        i = row["session"]
        mean, sd = moments(losses[i - N:i])
        predicted = mean + PREDICTION * sd
        late = row["including_today"]
        table.append((row["date"], row["loss"], row["var"], late, predicted,
                      row["breach"], int(row["loss"] > late), int(row["loss"] > predicted)))
    changes = [r[0] for r in table if r[5] != r[7]]
    same = sum(r[6] == r[7] for r in table)
    different = sum(r[3] != r[4] for r in table)
    print(f"Prediction limit: {sum(r[7] for r in table)} breaches. "
          f"Changes from the original: {', '.join(changes) or 'none'}.")
    print(f"Shifted vs. predictive: {same} matching decisions, {different} different limits.")
    if filename:
        with filename.open("x", encoding="ascii", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(("date", "loss", "prior_250", "including_today", "predictive",
                             "prior_breach", "including_today_breach", "predictive_breach"))
            writer.writerows(table)


def rolling_misses(np, values):
    """One ordered series per row. Exclude the outcome from both sums."""
    def prior_sum(x):
        prefix = np.empty_like(x)
        prefix[:, 0] = 0
        np.cumsum(x[:, :-1], axis=1, out=prefix[:, 1:])
        return prefix[:, N:] - prefix[:, :-N]

    mean = prior_sum(values) / N
    variance = (prior_sum(values * values) - N * mean * mean) / (N - 1)
    if not np.all(variance > 0):
        raise ArithmeticError("Nonpositive variance in the euro data")
    gap = values[:, N:] - (mean + float(QUANTILE) * np.sqrt(variance))
    if not np.all(np.abs(gap) > 1e-12):
        raise ArithmeticError("A close comparison needs a higher precision check")
    return gap > 0


def reorders(np, losses, seed, groups, bounds):
    """Draw whole orderings with replacement. Refit after each change in order."""
    generator = np.random.Generator(np.random.PCG64([20261230, seed]))
    totals = Counter()
    by_year = np.zeros(len(bounds), dtype=np.int64)
    for start in range(0, DRAWS, 64):
        size = min(64, DRAWS - start)
        draws = np.broadcast_to(losses, (size, len(losses))).copy()
        for first, stop in groups:
            block = draws[:, first:stop]
            generator.permuted(block, axis=1, out=block)
        hits = rolling_misses(np, draws)
        totals.update(hits.sum(axis=1).tolist())
        for j, (first, stop) in enumerate(bounds):
            by_year[j] += hits[:, first - N:stop - N].sum()
    if (sum(totals.values()) != DRAWS or
            sum(k * v for k, v in totals.items()) != by_year.sum()):
        raise ArithmeticError("Counts disagree across years")
    return {"byYear": by_year.tolist(), "counts": sorted([k, v] for k, v in totals.items())}


def show_order(returns, rows):
    """Check the published summaries using the recorded daily changes."""
    try:
        import numpy as np
    except ImportError as error:
        raise ValueError("--order requires NumPy 1.22 or later") from error
    if np.lib.NumpyVersion(np.__version__) < "1.22.0":
        raise ValueError("--order requires NumPy 1.22 or later")
    text = Path(__file__).with_name("losses.html").read_text(encoding="utf-8")
    section = re.findall(r'<script type="application/json" id="permutations">(.*?)</script>',
                         text, re.DOTALL)
    if len(section) != 1:
        raise ValueError("Missing or duplicate order results in losses.html")
    saved = json.loads(section[0])
    losses = np.array([-float(r) for _, r in returns])
    actual = np.array([row["breach"] for row in rows])
    if not np.array_equal(rolling_misses(np, losses[None, :])[0], actual):
        raise ArithmeticError("Original decisions differ from the decimal calculation")
    # Keep the original 250 losses at the start, except in the last comparison.
    boundaries = [N]
    for _, days in groupby(rows, key=lambda row: row["date"][:4]):
        boundaries.append(boundaries[-1] + sum(1 for _ in days))
    years = list(zip(boundaries, boundaries[1:]))
    cases = [("scored", [(N, len(losses))]), ("annual", years), ("all", [(0, len(losses))])]
    print(f"\n{len(actual)} forecasts, {actual.sum()} breaches. NumPy {np.__version__}. "
          f"{DRAWS:,} random orderings per comparison.")
    for seed, (name, groups) in enumerate(cases, 1):
        result = reorders(np, losses, seed, groups, years)
        counts = result["counts"]
        extreme = sum(n for count, n in counts if count >= actual.sum())
        ties = sum(n for count, n in counts if count == actual.sum())
        mean = sum(result["byYear"]) / DRAWS
        ranks = np.repeat([k for k, _ in counts], [n for _, n in counts])
        low, median, high = np.quantile(ranks, [.025, .5, .975], method="inverted_cdf")
        p = extreme / DRAWS
        se = math.sqrt(p * (1 - p) / DRAWS)
        print(f"{name}: mean {mean:.5f}, median {median}, middle 95% {low} to {high}.")
        print(f"  {extreme:,} reached the observed count, including {ties:,} ties. "
              f"Plus-one p = {(extreme + 1) / (DRAWS + 1):.5f}.")
        print(f"  Monte Carlo standard error: {se * 100:.4f} percentage points.")
        print("  Annual means:", ", ".join(f"{v / DRAWS:.5f}" for v in result["byYear"]))
        if result != saved.get(name):
            raise ValueError(
                f"{name} differs from the published counts. Check the file and use "
                "NumPy 2.5.0 to reproduce the original random stream."
            )
    print("All three distributions match losses.html.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Check all 7,167 rates against the ECB ZIP")
    parser.add_argument("--compare", type=Path, help="Check a dated 2022–25 daily report")
    parser.add_argument("--returns", type=Path, help="Write the original 2021–25 returns CSV")
    parser.add_argument("--scores", action="store_true",
                        help="Compare 99%% loss forecasts by period and calendar year")
    parser.add_argument("--intervals", action="store_true",
                        help="Resample paired 2000–20 scores with NumPy 1.22 or later")
    parser.add_argument("--chart", type=Path, help="Write the 2000–20 score chart to a new SVG")
    parser.add_argument("--limits", type=Path,
                        help="Write all three daily limits and decisions to a new CSV")
    parser.add_argument("--order", action="store_true",
                        help="Refit the threshold on reordered losses using NumPy 1.22 or later")
    args = parser.parse_args()
    try:
        with localcontext() as context:
            context.prec = 42
            rates = embedded(Path(__file__).with_name("losses.html"))
            if args.archive:
                if ecb(args.archive) != rates:
                    raise ValueError("ECB archive and local rates differ")
                print("All selected rates agree with the ECB archive.")

            if args.scores or args.intervals or args.chart:
                days = scored_days(changes(rates))
                by_year = {year: [result for _, result in group]
                           for year, group in groupby(days, key=lambda item: item[0])}
                if args.scores:
                    show_scores(by_year)
                if args.intervals:
                    show_intervals(by_year)
                if args.chart:
                    with args.chart.open("x", encoding="utf-8", newline="\n") as stream:
                        stream.write(chart(by_year))
                if not (args.compare or args.returns or args.limits or args.order):
                    return

            # Retain the original start date, warm-up and session numbers.
            timing = [pair for pair in rates if TIMING_START <= pair[0] <= TIMING_END]
            returns = changes(timing)
            rows = list(forecasts(returns))
            summarize(rows)
            if args.compare:
                compare(rows, args.compare)
                print("All dated forecasts and decisions agree.")
            if args.order:
                show_order(returns, rows)
            if args.order or args.limits:
                check_limits(returns, rows, args.limits)
            if args.returns:
                with args.returns.open("x", encoding="ascii", newline="") as out:
                    out.write("date,ret\n")
                    for day, ret in returns:
                        out.write(f"{day},{float(ret):.17g}\n")
    except (OSError, BadZipFile, csv.Error, ValueError, ArithmeticError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
