# When two Treasury spreads disagree

On 233 of 998 publication dates in 2022–25, the ten-year U.S. Treasury yield fell between the three-month and two-year yields. On those days a reader watching one spread saw an inversion while a reader watching the other saw an upward slope.

[Explore any date](https://mateobodon.com/risk-lab) · [Daily par yields](treasury.csv) · [Treasury’s method](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology)

![September 30, 2022 and 2024. The three-month yield rose by 140 basis points, the two-year fell by 56, and the ten-year fell by two.](september.svg)

Each line joins two observations of the same maturity. The ten-year barely moved between those dates. Its spread against the two-year went from −39 to +15 basis points. Against the three-month it went from +50 to −92.

## How close were the calls?

The calculation subtracts each shorter yield from the ten-year yield in whole basis points. One basis point is 0.01 percentage point. A negative result indicates inversion. A zero on either spread counts as a tie.

| Spread signs | Dates |
|---|---:|
| Only 10Y − 2Y negative | 78 |
| Only 10Y − 3M negative | 155 |
| Both negative | 463 |
| Both positive | 290 |
| At least one zero | 12 |

Require both spreads to be at least 10 basis points from zero and 120 disagreements remain. At 25 basis points, 20 remain. The disagreements cluster. Two stretches, one in 2022 and one in 2024, account for 139 of the 233 dates.

What about daily changes in those yields? [Seven groups of four](covariance/README.md) expose an impossible variance that passes every pairwise check.

## Reproduce the comparison

Use Python 3.10 or newer in this directory. The first two commands run offline with the standard library. The third checks the snapshot against [Treasury’s XML feed](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) without changing it.

```sh
python3 curve.py
python3 compare.py > comparison.svg
python3 curve.py --fetch
```

The U.S. Treasury publishes [daily par yields](https://catalog.data.gov/dataset/interest-rate-statistics-daily-treasury-yield-curve-rates) under CC0. Treasury fits the curve to indicative bid quotes. The CSV contains 12 maturities available throughout the first four full calendar years after the December 2021 method change. Yields are in percent. The calculation uses publication dates only and makes no recession forecast.

The [San Francisco Fed](https://www.frbsf.org/research-and-insights/publications/economic-letter/2022/05/current-recession-risk-according-to-yield-curve/) explains why economists follow both spreads. Codex prepared this comparison and its code.
