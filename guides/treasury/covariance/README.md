# Can you change just one variance?

The ten-year Treasury yield moved less from day to day in 2024 than in
2023. The variance of its daily changes fell from **55.78 to 33.07**
squared basis points. Put the lower figure into the 2023 covariance
matrix and leave every other entry alone. The implied correlation
with the seven-year yield is **1.27**.

A pair of rates gives away the mistake. With the two-month yield,
even checking every group of three would miss it.

[Daily yields](../treasury.csv) · [All substitutions](comparisons.csv) · [Derivations](PROOF.md) · [Reproduce the study](REPRODUCE.md)

## How four maturities expose the problem

Each tick marks the **smallest variance** a group permits for daily
changes in the two-month yield, holding the other 2023 entries fixed.
The dashed line marks its 2024 variance of 4.57 bp². Groups to the
right require more.

![All 11 pairs and 55 triples pass. Seven of 165 groups of four require a higher variance.](two-month.svg)

Take daily changes in the one-, two-, three- and six-month yields.
Weight them **1, −7, 2, 1** and add. The 2023 series had a variance
of 906.40 bp². The [two-month variance](comparisons.csv) fell from
23.12913 to 4.57213 bp². Its weight enters squared, so the reduction
is 49 × 18.557, or 909.29 bp². Subtracting it leaves **−2.89 bp²**.

No series had negative variance. The contradiction comes from combining
two years in a way that no set of observations could satisfy.
[See the groups](groups.csv) or [check the exact fractions](witnesses.py).

## When did other entries have to change?

For each of 12 maturities, substitute the next year’s variance into
the previous year’s matrix. Each year gives 12 separate substitutions
at each frequency.

| Base year | Daily failures | Weekly failures |
|:---|---:|---:|
| 2022 | 4 | 4 |
| 2023 | 12 | 12 |
| 2024 | 9 | 12 |

At each frequency all seven increases work by construction. Of the 29
decreases, **25 fail for daily changes** and **28 for weekly changes**.
The maturities move together and successive comparisons share a year.
These counts describe this sample. They do not estimate a probability.

## Which entries should move?

In the ten-year example, the lowest variance consistent with all
the other entries rounds to 55.27 bp². The smallest uniform increase
across the diagonal would bring the proposed 33.07 up to 51.36.
It also adds about 18.29 bp² to each of the other 11 variances.

If the target has to stay at 33.07, one simple alternative keeps the
correlations. Rescale each of the 11 covariances by the ratio of the
new standard deviation to the old one. The other maturities keep their
own variances and covariances.

Suppose the aim is to move those 11 entries as little as possible.
Measure the change by their Euclidean distance in bp². The condition
number is the ratio of the largest eigenvalue to the smallest. A large
ratio can make an inverse sensitive to small changes.

| Repair | Distance | Ratio |
|:---|---:|---:|
| Rescale | 33.0252 | 1,839 |
| Validity only | 28.6679 | Singular |
| Lower limit | 29.1068 | 1,852 |
| Both limits | 33.0044 | 1,839 |
| Ratio cap | 29.1100 | 1,839 |

Every row fixes the ten-year target and the other 11-by-11 block.
The nearest valid matrix is singular and has no inverse. The next
two choices use the rescaled matrix’s [smallest eigenvalue](comparisons.csv)
as a floor, first alone and then with the largest as a ceiling. The [last row](cap.csv)
lets both eigenvalues rise together.

Across the 25 daily failures, matching both bounds saves a median of
**0.43%** of the movement needed to keep correlations. Capping their
ratio instead saves **11.86%**. The weekly figures are 1.12% and 19.26%.
Each percentage compares two choices for the same substitution before
taking the median.

There’s a cost. Replace the 2023 variance of daily changes in the
one-month yield with its 2024 value. Minimizing movement under the
ratio cap raises its correlation with the two-month yield from
**0.20 to 0.77**. If that relationship is the input you trust, keep
the correlations. Distance alone cannot tell you which matrix will
predict risk better.

## Source and scope

The [U.S. Treasury par yields](https://catalog.data.gov/dataset/interest-rate-statistics-daily-treasury-yield-curve-rates)
cover 998 publication dates in 2022–25. Treasury fits its curves to
indicative bid quotes. Each substitution is a mathematical test on
changes in the published yields.

A [covariance adjustment](https://github.com/MateoBodon/fjs-dealias-portfolio/blob/f73d8acecfcdd19917d0d0d9e25911cfcf02b54d/src/fjs/overlay.py#L429-L475)
in Mateo Bodon’s mentored project prompted the question. Codex prepared
this separate Treasury analysis, proofs and code. It uses no observations
from that project and makes no claim about past portfolio results.
