# Reproducing the Treasury variance study

Run `python3 bounds.py` in `guides/treasury/covariance` with [treasury.csv](../treasury.csv) one directory above. It verifies the file and calculates the variance bounds using exact fractions. Expect **25 incompatible substitutions for daily changes and 28 for weekly changes**.

The following checks use only the standard library in Python 3.11 or later. The [numerical repairs](#recalculate-the-repairs) also need NumPy.

- `python3 witnesses.py` finds the smallest groups that expose contradictions missed by pairs. In the two-month example from 2023, seven groups of four should rule out the new variance. The program also checks the assumptions in the [proof](PROOF.md).
- `python3 sensitivity.py` varies the calendar rules described below.
- `python3 groups.py --figure 2M > check.svg` redraws the [two-month chart](two-month.svg). Compare the two images, then run `python3 -m unittest -q`.

## Sample and covariance estimates

The [U.S. Treasury](https://catalog.data.gov/dataset/interest-rate-statistics-daily-treasury-yield-curve-rates)
publishes the data under CC0. Run `python3 ../curve.py --fetch` with
internet access to compare the file with the annual XML feeds.
[Treasury’s method](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology)
uses indicative bids. The sample covers the first four complete
calendar years after the December 2021 change in method. It uses all
12 maturities available throughout, from one month to 30 years.

1. Convert two-decimal percentages to whole basis points. Within each
   year subtract each observation from the next. Do not fill holidays
   or annualize. The 998 dates give 248, 249, 249 and 248 daily changes
   spanning one to four calendar days.
2. For the weekly comparison, split by calendar year first. Keep the
   last published curve of each nonempty ISO week and difference those
   curves. The four samples have 51, 51, 52 and 52 changes spanning four
   to eight days. December 31, 2024 and January 3, 2025 belong to the
   same ISO week in separate samples. No change links them.
3. Center each year's changes and divide the cross products by the
   number of changes minus one. Replace one diagonal entry at a time
   with its value the following year. Each test starts from the
   untouched matrix. A variance exactly at the threshold passes.

The original design specified all adjacent years, the daily and weekly definitions and the ten-year comparison for 2023–24. The search for small contradictions, the sensitivity checks and the additional conditioning constraints followed the initial results.

## Calendar sensitivity

Each sample tests 36 substitutions. The last column counts invalid substitutions that still pass every pairwise check.

| Sample | Invalid | Missed |
|:---|---:|---:|
| Daily | 25 | 2 |
| Include the prior close¹ | 25 | 2 |
| Omit May 4, 2023² | 25 | 1 |
| Weekly | 28 | 3 |
| Omit split weeks³ | 29 | 4 |

¹ Include the previous year’s final published curve where available,
leaving 2022 alone. For the two-month example the same four weights now
give **+3.18 bp²**. The original **−2.89 bp²** contradiction disappears, though the full matrix still fails.

² The one-month yield rose 106 basis points on May 4, the largest
absolute move at that maturity in 2023. Omit just that increment across
all maturities. The one-month substitution now fails a pair check.

³ Drop every ISO week whose Monday and Sunday lie in different
calendar years. The weekly five-year substitution for 2022–23 now
fails without a pairwise warning.

## Recalculate the repairs

The reference run used Python 3.12.2 and NumPy 2.5.5 on Apple silicon. On macOS or Linux, create a fresh environment with `python3.12 -m venv .venv`. Activate it with `. .venv/bin/activate` and install NumPy with `python -m pip install numpy==2.5.5`.

```sh
python repairs.py
python certify.py
python verify.py
```

The last command checks the numerical results against the published
tables. Small differences in eigensolvers can affect the last digits.
The certificate checks enclosing bounds with integers and fractions,
without assuming exact floating-point eigenvalues. Different proposals
can give different interval endpoints. An error means the requested
precision has not been verified.

## Table columns and units

- [groups.csv](groups.csv) comes from `python3 groups.py`. Each group
  includes the changed maturity first. The threshold is `floor`. The
  comparison uses exact values before the table rounds them.
- [comparisons.csv](comparisons.csv) comes from `python repairs.py --csv`.
  The year identifies the starting matrix. `base` and `target` are
  variances, `pair` the tightest pair bound, `neighbor` its other term
  and `floor` the full bound. A verdict of `pair` means a pair fails,
  `joint` means the matrix fails despite all pairs passing. `shift` is
  the smallest uniform diagonal increase, before any software margin.
  The repair columns are empty for valid requests.
- `keep` preserves correlations. Its extreme eigenvalues are `h` and `H`.
  The nearest choices enforce positive semidefiniteness (`psd`), the
  lower limit `h` alone (`lower`) or both limits (`both`). Distances
  count each cross-covariance once. Covariances, variances, eigenvalues
  and distances use bp² throughout.
- [cap.csv](cap.csv) comes from `python cap.py`. `scale` is the lower
  spectral limit and `cap` times `scale` is the upper one. `lower_block`
  means the solver used the smallest eigenvalue of the unchanged block
  for the lower limit. Branch labels are numerical. The correlations
  shown are for the maturity with the largest absolute change from
  the original matrix. The final columns check spectral feasibility,
  relative trace imbalance, stationarity and the absolute dual gap
  divided by the larger of one and the half-squared distance.
- [intervals.csv](intervals.csv) comes from `python certify.py --csv`.
  Each median is taken down its own column. For the even weekly count,
  average the middle two. The saving is a percentage of that case’s
  distance under fixed correlations.

The underlying [case study](README.md) describes the contributions and
the limits of this comparison.
