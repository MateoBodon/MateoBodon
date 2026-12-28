"""Compare drought measurements across geographic scales. Python 3.11+, standard library.

Run python3 measure.py from this directory. No network or workbook reader required.
All reported rates are percentages. No calculation here estimates planted acres for 2026.
"""

from collections import defaultdict
from datetime import date
import csv
import json
from math import fsum
from pathlib import Path


DATA = Path(__file__).resolve().parent / "data"
DAYS = ("20260324", "20260331")
PUBLISHED = ("2026-03-26", "2026-04-02")
INDEX = {"27": 5, "30": 7, "38": 13, "46": 7}
INTENTIONS = {"27": 1040, "30": 4850, "38": 5835, "46": 1340}
PRIMARY = ("durum", "spring", "winter")


def read(path, column):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    result = {r[column]: r for r in rows}
    if len(rows) != len(result) or not all(result):
        raise ValueError(f"Missing or duplicate key in {path.name}")
    return result


def aggregate(values):
    """County totals to state totals. FIPS strings start with the two-digit state."""
    return {s: fsum(v for k, v in values.items() if k.startswith(s)) for s in INDEX}


def mean(weights, rates):
    if (
        not weights.keys() <= rates.keys()
        or min(weights.values()) < 0
        or not any(weights.values())
    ):
        raise ValueError("Invalid weight or unmatched geographic key")
    return fsum(v * rates[i] for i, v in weights.items()) / fsum(weights.values())


def reported(states, counties, weights, day, year):
    """All eligible uses, including failed acres. Keep map dates and release dates distinct."""
    area = {k: float(v[day + "_area_mi2"]) for k, v in counties.items()}
    dry = {k: float(v[day + "_dry_mi2"]) for k, v in counties.items()}
    rates = {k: 100 * dry[k] / area[k] for k in area}
    full = aggregate(area)
    drought = aggregate(dry)
    # Compute both averages from the same county margins.
    by_state = {s: 100 * drought[s] / full[s] for s in full}
    team_rate = {s: float(row[day + "_dry_pct"]) for s, row in states.items()}
    state_dry = fsum(float(r[day + "_dry_mi2"]) for r in states.values())
    state_area = fsum(float(r[day + "_area_mi2"]) for r in states.values())

    w = defaultdict(float)
    direct = {}
    for code, r in weights.items():
        a = float(r["acres_" + str(year)] or 0)
        w[r["county"]] += a
        # Deliberately omit the crosswalk for one diagnostic, exposing the loss.
        if code in counties:
            direct[code] = a
    st = aggregate(w)
    total = fsum(w.values())
    detail = {}
    for s in states:
        local = {k: v for k, v in w.items() if k.startswith(s)}
        county_rate = mean(local, rates)
        detail[s] = dict(
            state=by_state[s],
            county=county_rate,
            acres=st[s],
            contribution=(county_rate - by_state[s]) * st[s] / total,
        )
    result = dict(
        team=mean(INDEX, team_rate),
        area=100 * state_dry / state_area,
        equal=mean(dict.fromkeys(states, 1), team_rate),
        intentions=mean(INTENTIONS, team_rate),
        state=mean(st, by_state),
        county=mean(w, rates),
        join=mean(direct, rates),
        lost=total - fsum(direct.values()),
        acres=total,
        detail=detail,
    )
    change = fsum(v["contribution"] for v in detail.values())
    assert abs(change - (result["county"] - result["state"])) < 1e-9
    # Nearest 0.01 mi² for D1 and each term of None + D0. Conservative, no independence.
    bounds = []
    for sign in (-1, 1):
        adjusted = {
            k: min(100, max(0, 100 * (dry[k] + sign * 0.005) / (area[k] - sign * 0.010)))
            for k in area
        }
        bounds.append(mean(w, adjusted))
    result["rounding"] = bounds
    return result


def mapped(cells, day, classes=PRIMARY):
    """Hold the classified crop mask fixed. Change only the resolution of the dry share."""

    def vector(fields, prefix=""):
        return {k: sum(int(row[prefix + c]) for c in fields) for k, row in cells.items()}

    wheat, dry_wheat = vector(classes), vector(classes, day + "_")
    area, dry = vector(["cells"]), vector(["cells"], day + "_")
    for k in wheat:
        if not (
            0 <= dry[k] <= area[k]
            and 0 <= wheat[k] <= area[k]
            and 0 <= dry_wheat[k] <= min(dry[k], wheat[k])
            and 0 <= wheat[k] - dry_wheat[k] <= area[k] - dry[k]
        ):
            raise ValueError(f"Inconsistent overlap in {k}")
    w, a, d, y = map(aggregate, (wheat, area, dry, dry_wheat))
    county = {k: 100 * dry[k] / area[k] for k in area}
    state = {s: 100 * d[s] / a[s] for s in a}
    denom = sum(wheat.values())
    numerator = sum(dry_wheat.values())
    detail = {}
    for s, weight in w.items():
        local = {k: v for k, v in wheat.items() if k.startswith(s)}
        if weight:
            detail[s] = dict(
                state=state[s],
                county=mean(local, county),
                cell=100 * y[s] / weight,
                wheat=int(weight),
                tagged=int(y[s]),
            )
    return dict(
        state=mean(w, state),
        county=mean(wheat, county),
        cell=100 * numerator / denom,
        wheat=denom,
        tagged=numerator,
        detail=detail,
    )


def standardize(cells, day, *, states=False, minimum=1, edge=None):
    """Keep the overlap for each crop in each place. Give both crops the same weights.

    By default restrict to counties with both groups. An edge check instead conditions on
    places straddling the drought boundary. Report mass retained and the comparison on
    the same support before standardizing. Return differences in percentage points.
    """

    def total(fields, when=""):
        data = {k: sum(int(r[when + f]) for f in fields) for k, r in cells.items()}
        return aggregate(data) if states else data

    den = [total(fs) for fs in (("winter",), ("spring", "durum"))]
    num = [total(fs, day + "_") for fs in (("winter",), ("spring", "durum"))]
    area, dry = total(("cells",)), total(("cells",), day + "_")
    shared = [k for k in area if min(g[k] for g in den) >= minimum]
    if edge == "boundary":
        shared = [k for k in shared if 0 < dry[k] < area[k]]
    elif edge == "mixed":
        shared = [k for k in shared if 0 < num[0][k] + num[1][k] < den[0][k] + den[1][k]]
    elif edge is not None:
        raise ValueError("Unknown comparison")
    if not shared:
        raise ValueError("No common geography")
    rates = [{k: 100 * y[k] / n[k] for k in shared} for y, n in zip(num, den)]
    own = [{k: n[k] for k in shared} for n in den]
    pooled = {k: own[0][k] + own[1][k] for k in shared}
    part = [int(sum(w.values())) for w in own]
    share = [100 * a / sum(n.values()) for a, n in zip(part, den)]

    def contrast(left, right):
        winter = mean(left, rates[0])
        spring = mean(right, rates[1])
        return dict(winter=winter, spring_durum=spring, gap=winter - spring)

    return dict(
        groups=len(shared),
        cells=part,
        retained=share,
        raw=contrast(*own),
        pooled=contrast(pooled, pooled),
        winter_weights=contrast(own[0], own[0]),
        spring_weights=contrast(own[1], own[1]),
        mean_absolute_gap=mean(pooled, {k: abs(rates[0][k] - rates[1][k]) for k in shared}),
    )


def change(cells):
    """Matched cells. Two weekly totals on their own would identify only the net change."""
    fields = ("neither", "left", "entered", "both")
    result = {s: dict.fromkeys(fields, 0) for s in INDEX}
    for k, r in cells.items():
        n = sum(int(r[w]) for w in PRIMARY)
        a, b = [sum(int(r[d + "_" + w]) for w in PRIMARY) for d in DAYS]
        common = int(r["wheat_both_dates"])
        groups = (n - a - b + common, a - common, b - common, common)
        if min(groups) < 0:
            raise ValueError(f"Inconsistent weekly counts in {k}")
        for label, size in zip(fields, groups, strict=True):
            result[k[:2]][label] += size
    return {**result, "total": {f: sum(t[f] for t in result.values()) for f in fields}}


def compare(cells, day):
    # Exploratory follow-up to the contrast between crops. Vary the support and weights.
    shared = {
        k: r
        for k, r in cells.items()
        if int(r["winter"]) > 0 and int(r["spring"]) + int(r["durum"]) > 0
    }
    return {
        "state": standardize(cells, day, states=True),
        "state_shared": standardize(shared, day, states=True),
        "county": standardize(cells, day),
        "minimum": {n: standardize(cells, day, minimum=n) for n in (100, 1000, 10000)},
        "boundary": standardize(cells, day, edge="boundary"),
        "mixed": standardize(cells, day, edge="mixed"),
    }


def compute(root=DATA):
    states = read(root / "states.csv", "code")
    counties = read(root / "counties.csv", "county")
    weights = read(root / "weights.csv", "fsa")
    cells = read(root / "cells.csv", "county")
    check = json.loads((root / "sensitivity.json").read_text())
    assert set(cells) == set(counties) and len(counties) == 262
    assert set(states) == set(INDEX) == {k[:2] for k in counties}
    rows = []
    for index, day in enumerate(DAYS):
        spatial = mapped(cells, day)
        base = check["phase"][0]
        sample = check["phase"][index + 1]
        assert sum(base) == spatial["wheat"] and sum(sample) == spatial["tagged"]
        rows.append(
            dict(
                conditions=day,
                release=PUBLISHED[index],
                fsa={yr: reported(states, counties, weights, day, yr) for yr in (2024, 2025)},
                mapped=spatial,
                comparison=compare(cells, day),
                spring_only=mapped(cells, day, ("spring",)),
                durum=mapped(cells, day, ("durum",)),
                spring=mapped(cells, day, ("spring", "durum")),
                winter=mapped(cells, day, ("winter",)),
                combined=mapped(cells, day, PRIMARY + ("double",)),
                phases=[100 * n / d for n, d in zip(sample, base, strict=True)],
                shifts=[100 * n / spatial["wheat"] for n in check["shifts"][index]],
            )
        )
    return rows


def show_date(day):
    return date(int(day[:4]), int(day[4:6]), int(day[6:])).isoformat()


def describe(rows):
    for r in rows:
        print(f"\nMap dated {show_date(r['conditions'])}, released {r['release']}")
        v = r["fsa"][2025]
        print(f"Fixed four-state index {v['team']:.2f}%    Combined area {v['area']:.2f}%")
        print(f"{'Weights':<26} {'State':>9} {'County':>9} {'Cell':>9}")
        for year in (2025, 2024):
            q = r["fsa"][year]
            print(f"FSA reports, {year}          {q['state']:8.2f}% {q['county']:8.2f}%")
        for group, key in [
            ("Wheat classes", "mapped"),
            ("Durum + spring", "spring"),
            ("Winter", "winter"),
            ("Spring", "spring_only"),
            ("Durum", "durum"),
            ("Include double crops", "combined"),
        ]:
            v = r[key]
            print(f"{group:<26} {v['state']:8.2f}% {v['county']:8.2f}% {v['cell']:8.2f}%")
        for year, q in sorted(r["fsa"].items()):
            print(
                f"{year} without crosswalk  {q['join']:.2f}%  ({q['lost']:,.2f} reported acres omitted)"
            )
        v = r["mapped"]
        print(f"{v['tagged']:,} of {v['wheat']:,} wheat cells matched D1 or worse")
        for kind, label in (("phases", "Four 60 m subgrids"), ("shifts", "One-cell offsets")):
            print(f"{label}   {min(r[kind]):.3f} to {max(r[kind]):.3f}%")


def overview(rows, movement):
    def line(name, left, right):
        print(f"{name:<25}{left:7.2f}% {right:12.2f}% {left - right:9.2f} pp")

    for r in rows:
        print(f"\nConditions on {show_date(r['conditions'])}, released {r['release']}")
        print("Share of 2025 wheat-class cells inside moderate or worse drought in 2026")
        print(f"{'Comparison':<25}{'Winter':>8}{'Spring+durum':>14}{'Gap':>13}")
        comp = r["comparison"]
        line("As mapped", r["winter"]["cell"], r["spring"]["cell"])
        for key, caption in [
            ("state", "Same state weights"),
            ("county", "Same county weights"),
            ("boundary", "At the boundary only"),
        ]:
            match = comp[key]
            rates = match["pooled"]
            line(f"{caption} ({match['groups']})", rates["winter"], rates["spring_durum"])
        fraction = sum(comp["boundary"]["cells"]) / sum(comp["county"]["cells"])
        print(
            f"Counties crossing the D1 line account for {fraction:.2%} of the shared county weight."
        )
    m = movement["total"]
    print(f"\nD1+ status across both maps, same {sum(m.values()):,} wheat cells")
    print(f"Entered {m['entered']:,}   Left {m['left']:,}   Net {m['entered'] - m['left']:+,}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--detail", action="store_true", help="Include the four-state rule and other weights"
    )
    mode.add_argument(
        "--json", action="store_true", help="Print every result in machine-readable form"
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Use the normal Python interpreter with assertions enabled")
    rows = compute()
    movement = change(read(DATA / "cells.csv", "county"))
    if args.json:
        print(json.dumps(dict(maps=rows, movement=movement), indent=2))
        return
    overview(rows, movement)
    if args.detail:
        describe(rows)


if __name__ == "__main__":
    main()
