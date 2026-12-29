"""Draw the monthly drawdown comparison shown on the GitHub profile.

Run with Python 3.10 or later and an authorized copy of the July 2026 Microalpha report.
    python3 drawdowns.py daily.csv > drawdowns.svg

The report attributes market and cash returns to the Kenneth R. French Data
Library. Only the strategy pays modeled costs. The figure shows each month's
largest drawdown from the running high, rounded to one decimal place.
https://mateobodon.github.io/microalpha/market-case/

Codex prepared this chart from the published backtest.
"""
import csv
from datetime import date
import hashlib
import io
from pathlib import Path
import sys

REPORT = "b2edc34b030163f88d6748823c4b1b1c9816203c93fc8e83abac036cf6b3b4a9"


def drawdowns(rows, column):
    """Carry each peak forward, including the initial investment of one."""
    wealth = peak = 1.0
    result = []
    for row in rows:
        wealth *= 1.0 + float(row[column])
        peak = max(wealth, peak)
        result.append(wealth / peak - 1.0)
    return result


def chart(data):
    data = data.replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != REPORT:
        raise ValueError("The daily report differs from the July 2026 study file.")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    dates = [date.fromisoformat(row["date"]) for row in rows]
    if len(rows) != 2198 or dates != sorted(set(dates)):
        raise ValueError("Expected 2,198 distinct trading dates in order.")

    months = sorted({(d.year, d.month) for d in dates})
    step = 478 / len(months)

    def x(day):
        return 75 + step * (months.index((day.year, day.month)) + 0.5)

    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 346" '
           'width="768" height="461" role="img" aria-labelledby="title details">',
           '<title id="title">Drawdowns in two simulated U.S. stock portfolios</title>',
           '<desc id="details">Each bar shows one month’s largest decline from the portfolio’s running high '
           'over the same dates, January 2017 to September 2025. The daily rule reached '
           'its worst drawdown in December 2018 and the fixed allocation in March 2020.</desc>',
           '<rect width="576" height="346" fill="#f8fafc"/>',
           '<g font-family="Arial, sans-serif" font-size="20" fill="#364862">']

    for key, name, ink, top in (
        ("strategy_net", "Daily rule", "#153eb0", 54),
        ("static_risk_matched", "Fixed allocation", "#a13f14", 207),
    ):
        values = drawdowns(rows, key)
        loss = min(values)
        when = dates[values.index(loss)]
        trough = f"{when:%b} {when.day}, {when.year}"
        monthly = dict.fromkeys(months, 0.0)
        for day, dd in zip(dates, values):
            m = (day.year, day.month)
            monthly[m] = max(monthly[m], round(-100 * dd, 1))
        if loss < -0.25:
            raise ValueError("The decline exceeds the chart scale.")
        out.extend([
            f'<text x="75" y="{top-17}" fill="{ink}" font-size="23" font-weight="bold">{name}</text>',
            f'<text x="553" y="{top-17}" text-anchor="end">−{abs(loss):.1%} on {trough}</text>',
        ])
        for level in (0, 10, 20):
            y = top + 4*level
            label = f"−{level}%" if level else "0%"
            out.append(f'<path d="M75 {y}h478" stroke="#bdcadb"/>')
            out.append(f'<text x="64" y="{y+7}" text-anchor="end">{label}</text>')
        for year in (2019, 2021, 2023, 2025):
            out.append(f'<path d="M{x(date(year,1,1)):.2f} {top}v98" stroke="#d5ddeb" '
                       'stroke-dasharray="3 4"/>')
        for i, decline in enumerate(monthly.values()):
            left = 75 + i * step + 0.35
            out.append(f'<rect x="{left:.2f}" y="{top}" width="{step-0.7:.2f}" '
                       f'height="{4*decline:.1f}" fill="{ink}"/>')
        worst = monthly[(when.year, when.month)]
        out.append(f'<circle cx="{x(when):.2f}" cy="{top + 4*worst:.1f}" '
                   f'r="5.5" fill="{ink}" stroke="white" stroke-width="1.7"/>')
    for year in (2017, 2019, 2021, 2023, 2025):
        out.append(f'<text x="{x(date(year,1,1)):.2f}" y="330" text-anchor="middle">{year}</text>')
    out.append("</g></svg>")
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 drawdowns.py daily.csv > drawdowns.svg")
    print(chart(Path(sys.argv[1]).read_bytes()))
