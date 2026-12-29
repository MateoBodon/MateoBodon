# Updating one variance in a Treasury risk model

Replacing just one variance can invalidate a covariance matrix even when every pair of yields looks plausible. Substitute the 2024 variance of daily changes in the two-month Treasury yield into the 2023 matrix. Every pair and triple passes, yet **seven groups of four imply a negative variance.**

To find the smallest variance the matrix permits, regress changes in that yield on changes in the other yields. As long as you keep the covariances fixed, the variance of the fitted values is a lower bound on the new variance. Anything smaller would require a negative residual variance.

[Daily par yields](../treasury.csv) · [All substitutions](comparisons.csv) · [Proofs](PROOF.md) · [Reproduction](REPRODUCE.md)

## A contradiction in four maturities

The two-month variance fell from 23.13 to 4.57 squared basis points (bp²). The tightest bound from any single other maturity was 3.42 bp². Using all eleven gave a bound of 5.87 bp². The chart shows how early the problem appears as we add maturities.

![Each tick marks the minimum two-month variance for one group. All 11 pairs and 55 triples permit 4.57 bp². Seven of 165 groups of four require more.](two-month.svg)

Each group includes the two-month yield. A tick to the right of the dashed line means the group rules out the 2024 variance.

For a direct check, take the daily changes in one-, two-, three- and six-month yields. Give them weights **1, −7, 2 and 1**, respectively. The weighted sum had a variance of 906.40 bp² in 2023.

The two-month variance enters that sum’s variance with a factor of (−7)² = 49. Lowering it by 18.557 bp² while keeping every other entry fixed removes 909.29 bp². That leaves **−2.89 bp²**. The contradiction comes from mixing estimates across years. Each year’s data on its own gives a valid matrix.

[Compare the groups](groups.csv) · [Check the exact calculation](witnesses.py) · [Change the sampling dates](REPRODUCE.md#calendar-sensitivity)

## Choosing which estimates to keep

For the ten-year yield, the problem is easier to spot. Replace 55.78 bp² in 2023 with 33.07 bp² in 2024. With the old covariances, the implied correlation with the seven-year yield rises to 1.27.

- **Keep every other entry.** The ten-year variance must be at least 55.27 bp², rounded to two decimals.
- **Increase every variance equally.** The smallest such adjustment adds about 18.29 bp² to all twelve variances. The ten-year estimate ends up at 51.36 bp².
- **Keep the new variance and the old correlations.** Multiply each of the eleven ten-year covariances by the ratio of the new standard deviation to the old one. All other entries stay fixed.

The last choice is a useful benchmark if the new variance is firm. There are alternatives if you trust some of the old covariances more than the correlations.

## The cost of keeping the matrix invertible

Fix the ten-year variance at 33.07 bp² and leave the other eleven maturities’ block untouched. Measure the change in the eleven cross-covariances by their Euclidean distance from the old values. The nearest valid matrix is singular. A model that needs an inverse has to move farther.

The condition number of a positive definite matrix is the ratio of its largest eigenvalue to its smallest. A large ratio can make the inverse sensitive to small changes. Use the matrix that preserves correlations as the reference for both eigenvalues.

A floor holds the smallest eigenvalue at or above the reference minimum. An upper bound keeps the largest at or below the reference maximum. Each move is the distance in bp². The ratio is the resulting condition number.

| Constraint | Move | Ratio |
|:---|---:|---:|
| Keep correlations | 33.0252 | 1,839 |
| Any valid matrix | 28.6679 | Singular |
| Lower bound | 29.1068 | 1,852 |
| Add an upper bound | 33.0044 | 1,839 |
| Ratio cap alone | 29.1100 | 1,839 |

Capping the ratio lets both eigenvalues rise together. In this example it keeps the condition number at the reference level with almost the same distance as a floor alone. The [derivation](PROOF.md) explains why fixing both limits can cost so much more.

## Results across maturities

For each pair of adjacent years, start from the earlier year’s matrix. Replace each variance in turn with its value in the following year, resetting the matrix between tests. Of the 36 substitutions at each frequency, all seven increases work by construction. Of the 29 cuts, 25 fail for daily changes and 28 for weekly changes.

The table counts failures by the year of the starting matrix.

| Base year | Daily | Weekly |
|:---|---:|---:|
| 2022 | 4 | 4 |
| 2023 | 12 | 12 |
| 2024 | 9 | 12 |

For each failure, compare the distance under each constraint with the distance needed to preserve correlations. Fixing both limits saved a median of 0.43% for daily changes and 1.12% for weekly changes. [Capping the ratio](cap.csv) saved 11.86% and 19.26%, respectively.

A small change in covariances can still mean a large change in correlations. In the one-month example for 2023 to 2024, the solution under the ratio cap raised the correlation of daily one- and two-month changes from 0.20 to 0.77. If a model depends on that relationship, preserving correlations may matter more than minimizing distance.

## Data and scope

The [U.S. Treasury](https://catalog.data.gov/dataset/interest-rate-statistics-daily-treasury-yield-curve-rates) fits par yield curves to indicative bid quotes. The study uses 998 publication dates from 2022 through 2025. The maturities move together and adjacent comparisons share a year, so the counts describe this sample. The tests measure mathematical consistency and the size of a repair. Forecast accuracy would require a separate comparison.

A [covariance adjustment](https://github.com/MateoBodon/fjs-dealias-portfolio/blob/f73d8acecfcdd19917d0d0d9e25911cfcf02b54d/src/fjs/overlay.py#L429-L475) in Mateo Bodon’s mentored project prompted the question. Codex prepared this separate Treasury analysis, its proofs and code. It uses no observations from the earlier project.
