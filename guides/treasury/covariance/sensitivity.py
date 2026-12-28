"""Calendar and single-observation checks. These follow the original comparison."""

from collections import Counter
from datetime import date

from bounds import changes, proposals, rates
from witnesses import CONTRASTS, contrast


def variants():
    source = rates()
    first = min(source)
    daily = {year: changes(x, False) for year, x in source.items()}
    yield "Original daily", daily
    with_previous = {
        year: changes((source[year - 1][-1:] if year > first else []) + x, False)
        for year, x in source.items()
    }
    yield "Include preceding December for 2023–25", with_previous
    delta = daily[2023]
    i = max(range(len(delta)), key=lambda j: abs(delta[j][0]))
    when = source[2023][i + 1][0]
    if when != date(2023, 5, 4) or delta[i][0] != 106:
        raise ValueError("Review the largest one-month change")
    trimmed = {**daily, 2023: delta[:i] + delta[i + 1 :]}
    yield "Omit the change ending May 4, 2023, across all maturities", trimmed

    yield "Original weekly", {year: changes(x, True) for year, x in source.items()}

    def within(day):
        y, w, _ = day.isocalendar()
        return date.fromisocalendar(y, w, 1).year == date.fromisocalendar(y, w, 7).year

    strict = {
        year: changes([(d, v) for d, v in x if within(d)], True) for year, x in source.items()
    }
    yield "Drop ISO weeks crossing a calendar-year boundary", strict


def report():
    for name, dx in variants():
        rec = list(proposals(dx))
        print(name, "changes", *map(len, dx.values()))
        count = Counter(r["verdict"] for r, m in rec)
        print("  Failures", count["pair"] + count["joint"], "of", len(rec))
        print(
            "  Pairwise misses:",
            *(
                f"{r['year']}→{r['year'] + 1} {r['tenor']}"
                for r, m in rec
                if r["verdict"] == "joint"
            ),
        )
        if len(dx[2023]) > 200:
            for r, m in rec:
                if r["year"] == 2023 and r["tenor"] in CONTRASTS:
                    _, value = contrast(r, m, CONTRASTS[r["tenor"]][0])
                    print(f"  {r['tenor']} contrast: {float(value):.6f} bp²")


if __name__ == "__main__":
    report()
