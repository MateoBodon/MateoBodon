# Two measures of Treasury yield curve inversion

On September 30, 2022, the U.S. Treasury reported a higher par yield at two years than at ten years. The three-month yield was lower than both. Two years later the ten-year yield had moved just two basis points, yet **both comparisons had reversed**.

[![U.S. Treasury par yields on September 30, 2022 and 2024. The two-year fell from 4.22% to 3.66%, the ten-year fell from 3.83% to 3.81%, and the three-month rose from 3.33% to 4.73%.](september.svg)](https://mateobodon.com/risk-lab?date=2024-09-30)

The lines connect the two September observations. To measure the slope between maturities, subtract the shorter yield from the ten-year yield. A negative spread means that part of the curve is inverted. One basis point is 0.01 percentage point.

| Date | 10Y − 2Y | 10Y − 3M |
|:---|---:|---:|
| [Sep 30, 2022](https://mateobodon.com/risk-lab?date=2022-09-30) | −39 bp | +50 bp |
| [Sep 30, 2024](https://mateobodon.com/risk-lab?date=2024-09-30) | +15 bp | −92 bp |

## Inversions across the curve

The spreads had **opposite signs on 233 of 998 publication dates** from 2022 through 2025. On those dates the ten-year yield lay strictly between the two shorter yields.

| Ten-year yield | Dates |
|:---|---:|
| Below 2Y, above 3M | 78 |
| Above 2Y, below 3M | 155 |
| Below both | 463 |
| Above both | 290 |
| Equal to either | 12 |

**Exactly one spread was negative on 236 dates.** The extra three were August 27, 29 and 30, 2024. The three-month yield exceeded the ten-year yield while the two-year and ten-year yields were equal.

Two stretches account for 139 of the 233 dates with opposite signs. From July 6 to October 17, 2022, the ten-year yield stayed below the two-year yield and above the three-month yield for 72 consecutive observations. From September 6 to December 12, 2024, the order reversed for 67 observations. A tie ends a run.

Some differences were small. Requiring each spread to be at least 10 basis points from zero leaves 120 dates with opposite signs. At 25 basis points, 20 remain.

## Data and calculation

The U.S. Treasury [fits a par yield curve](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology) to indicative bid quotes. The [daily file](treasury.csv) contains yields in percent for all 12 maturities available throughout the first four full years after the December 2021 method change. Treasury publishes the [source series](https://catalog.data.gov/dataset/interest-rate-statistics-daily-treasury-yield-curve-rates) under CC0.

From this directory, use Python 3.10 or later. These commands use the standard library and work offline. The first prints the counts and all runs of opposite signs. The second draws the figure.

```sh
python3 curve.py
python3 compare.py > y.svg
```

With internet access, `python3 curve.py --fetch` checks the file against [Treasury’s XML feed](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed) without changing it.

The [San Francisco Fed](https://www.frbsf.org/research-and-insights/publications/economic-letter/2022/05/current-recession-risk-according-to-yield-curve/) explains why economists track both spreads.

Two studies use daily changes in these yields. The [percentile comparison](cutoffs/README.md) counts rises above the previous year’s 99th percentile. The [covariance study](covariance/README.md) shows how replacing one variance can imply a negative variance for a combination of four maturities.

Codex prepared the comparison and code.
