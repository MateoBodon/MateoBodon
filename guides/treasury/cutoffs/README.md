# Large rises in Treasury yields

The seven-year Treasury yield rose by more than 16 basis points on **five days in 2024**. Raise the cutoff to 17 and only **two days** remain. The other three rises were exactly 17 basis points.

Both cutoffs come from 2023. The largest daily increases that year were 17, 17 and 16 basis points. Which one to use depends on whether the aim is to describe the past year or set a limit for a new observation.

| Date in 2024 | Yield change |
|:---|:---|
| Feb 2 | 3.83% to 4.02% (+19 bp) |
| Feb 13 | 4.16% to 4.33% (+17 bp) |
| Apr 10 | 4.38% to 4.59% (+21 bp) |
| Jun 7 | 4.28% to 4.45% (+17 bp) |
| Oct 4 | 3.71% to 3.88% (+17 bp) |

To explore the dates, go to [changes.html](changes.html) on GitHub, choose **Download raw file** and open the saved file in a browser. Switch from the third largest increase to the second to see which dates drop out.

At ten years, both ranks give the same cutoff. On June 7 the ten-year yield also started at 4.28%, but it rose to 4.43%. That 15 bp increase matched the cutoff and falls outside the count.

## Two ways to choose a cutoff

**The historical percentile.** Sort the 249 changes in 2023 from smallest to largest. The first rank that covers at least 99% of the sample is 247, third from the top. This is the nearest-rank 99th percentile. At seven years, the cutoff was 16 bp.

**A limit for one more observation.** Suppose the 249 changes and the next change are exchangeable, so their joint distribution is unchanged by rearranging them. With distinct values, the next change has an equal chance of taking each of 250 ranks. It exceeds the third largest of the earlier changes in three of those ranks, or 1.2% of the time. The second largest gives 2/250, or 0.8%. It is the least restrictive fixed rank that keeps that chance at or below 1%. At seven years, it gives 17 bp.

Ties can only lower these probabilities when the comparison is strict. The calculation averages over the earlier sample as well as the next change. It gives no 1% guarantee for a particular fitted cutoff or for Treasury yields over time.

## Results across the curve

For each maturity and year from 2022 through 2024, take the two ranks above and hold the resulting cutoffs fixed throughout the next calendar year. There are 248 or 249 changes in each year. The same ranks apply to both sample sizes.

| Rule | Changes counted |
|:---|:---|
| Above the third largest | 55 on 33 dates |
| At or above the third largest | 68 on 41 dates |
| Above the second largest | 38 on 26 dates |

Switching ranks changes 26 of the 36 cutoffs, but only 12 counts. A cutoff can move without crossing any later observation. The chart opens at seven years, an example chosen after comparing all 36 cases because three rises landed on the same boundary.

The 8,952 later changes span 12 maturities and 746 dates. Several maturities can cross their cutoffs on the same day, and the year used to count changes in one comparison sets the cutoffs in the next. Treating each crossing as an independent event would miss both connections.

## Possible counts

Even if the year labels could be reassigned freely, **three and four would be impossible counts** for the seven-year comparison using the third largest change.

Pool the 249 changes from each year. Only two exceed 17 bp and five more equal it. Assign any 249 changes to the earlier year and the rest to the later year. Recalculate the cutoff from the earlier group each time.

- At 17 bp or higher, at most two changes in the whole pool exceed the cutoff.
- Below 17 bp, at least seven exceed it. At most two of those seven can belong to the earlier group, since its third largest change sets the cutoff. At least five must belong to the later group.

The same argument gives a short test for any rank. Write the pooled changes in descending order as *v*₁, *v*₂, … and let *k* be the cutoff rank from the top. For any positive count *x* up to the size of the later group, compare positions *x* and *x + k*.

**A count of *x* is possible exactly when the value at *x* is larger than the value at *x + k*.**

If the values are equal, a cutoff at or above that value leaves fewer than *x* changes above it. A lower cutoff puts at least *x + k* above it. At most *k − 1* of those can be in the earlier group, leaving at least *x + 1* in the later group.

If the values differ, assign the largest *x* changes to the later group and the next *k* to the earlier group. Every remaining change is at or below the cutoff, so the other labels can be filled in any order. Zero is always possible by putting the largest *k* changes in the earlier group.

### Exact assignment probabilities

Give each assignment of year labels equal weight, keeping group sizes fixed. At seven years, the chance of at least three crossings then equals the chance of at least five. Both are **22.49%**. That is the proportion of assignments with at most two earlier labels among the seven largest changes. If all 498 changes were distinct, the chance of at least three would be 50%.

This comparison isolates what ties do to the count. It reassigns changes already in the file. It does not simulate new yield paths or estimate next year’s probability.

[The calculation](counts.py) counts assignments without listing them. For exactly *x* crossings, the cutoff must be the pooled value at position *x + k*. If *H* changes are higher and *T* equal it, put exactly *H − x* of the higher changes and at least *k − (H − x)* of the ties in the earlier group. Fill its remaining places from below the cutoff. Each observation has its own label, including those with identical values.

[Chakraborti and van der Laan](https://pure.tue.nl/ws/files/1486544/533092.pdf) study how ranks in two samples compare. For independent, identically distributed observations without ties, [Hulsman’s Proposition 6](https://arxiv.org/pdf/2210.14735#page=18) gives the corresponding beta-binomial distribution for the number at or below a coverage cutoff.

## Data and reproduction

The [daily file](../treasury.csv) contains U.S. Treasury par yields for 2022–25. Treasury [fits the curve to indicative bid quotes](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology) and publishes the [series under CC0](https://catalog.data.gov/dataset/interest-rate-statistics-daily-treasury-yield-curve-rates). A basis point is 0.01 percentage point. Convert each yield to integer basis points before subtracting the previous published value. Keep declines and zeros. Exclude changes that cross a year boundary.

Run `python3 counts.py` in this directory for all 36 comparisons. It uses the file one directory above and the standard library in Python 3.10 or later.

`python3 counts.py --csv` lists the dates above each cutoff separately from the dates that matched it. Add `--include-boundary` to include December-to-January changes in the later year. The strict totals stay at 55 and 38, although the extra observations can change the assignment probabilities.

`python3 counts.py --law 7Y` gives the probability of each count in the seven-year example and the probability of reaching or exceeding that count. The last column shows the upper tail if all changes were distinct. The defaults are 2024 and the third largest change. Use `--year 2025` or `--rank 2` to change either choice.

`python3 counts.py --check` compares the chart inputs with the daily file. For an independent check of the formulas, run `python3 test_counts.py` to enumerate all assignments in small samples.

[Check the source file against Treasury](../README.md#data-and-calculation) · [Explore the yield curve](https://mateobodon.com/risk-lab)

Codex prepared this analysis, proof, code and interactive comparison.
