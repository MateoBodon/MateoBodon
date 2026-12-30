# Forecasting losses on the euro

On nine days in 2024, the euro’s loss against the dollar exceeded the model’s 99% threshold. Estimating volatility from the last 63 days instead of 250 cut the count to eight. **The shorter window still gave a worse forecast.**

Only seven dates appeared on both lists. When the euro crossed the longer window’s threshold, the loss exceeded it by 29 basis points on average. For the shorter window, that gap was 37 basis points.

In 2023 the reverse happened. The shorter window raised the breach count from one to three. On 223 of 255 days, the shorter window set a lower threshold and the loss still stayed below it. The improvement on those days more than offset the extra breaches.

[Download the interactive study](losses.html) using **Download raw file** on GitHub, or **More file actions → Download** on a phone. Open the file in a browser. Compare six forecasts on the same dates, inspect a [timing error a spreadsheet can hide](#a-window-that-ends-one-day-late) or see how [the order of the losses](#the-order-of-the-losses) changes the breach count.

## Measuring the size of a miss

A loss is the percentage decline in the dollar value of a euro between successive European Central Bank reference rates. A 1% gain counts as a loss of −1%. The model adds about 2.326 sample standard deviations to the mean loss over the previous 250 changes. This gives the 99th percentile of a normal distribution with that mean and standard deviation. The shorter window changes only the standard deviation, using the previous 63 changes.

At 99% coverage, a loss would exceed the threshold about once in 100 days. A forecast set high enough could avoid every breach and still overstate the risk on most days. The [quantile score](https://scores.readthedocs.io/en/stable/tutorials/Quantile_Loss.html) accounts for both kinds of error.

- For a loss above the threshold, multiply the gap by 0.99.
- For a loss below the threshold, multiply the gap by 0.01.

A loss one basis point above the threshold carries the same penalty as a loss 99 basis points below it. A basis point is 0.01 percentage points. Lower average scores are better.

| Year | 250 days | 63 days |
| --- | ---: | ---: |
| 2023 | 1.508 | 1.405 |
| 2024 | 1.908 | 1.998 |

The table gives average daily scores in basis points. In 2024 the shorter window saved 0.061 basis points per day on losses below the threshold but cost 0.151 more on losses above it. Both figures use all 256 dates as the denominator.

## The role of 2008 and 2015

The 2022–25 results prompted this comparison. On 5,373 earlier dates in 2000–20, the shorter window lowered the average score from 1.972 to 1.871 basis points. It scored better in 13 of 21 years. Together, **2008 and 2015 accounted for 87%** of the net reduction in the sum of daily scores.

![The shorter window scored better in 13 years. The largest drops in its score relative to the longer window came in 2008 and 2015. Its largest increase came in 2016.](windows.svg)

On December 19, 2008 the euro lost 4.63%. The longer window put the threshold at 1.95%. The shorter window had already moved up to 2.85%. Both forecasts missed the drop, but the shorter window came much closer.

In 2021 and again in 2026 through December 29, shortening the window raised the breach count from two to six and worsened the score. Both years appear separately in the study. The 2021 observations supply the initial history for the 2022 forecasts.

<details>
<summary>Uncertainty and alternative forecasts</summary>

To compare like dates, subtract the 250-day score from the 63-day score each day. The average difference in 2000–20 was −0.1011 basis points. Resampling consecutive blocks of these differences preserves stretches of calm and volatile days together.

With 63-day blocks, the middle 95% of 10,000 resampled averages ran from −0.2150 to just below zero. With 21-day blocks the range was −0.1945 to −0.0098. With 250-day blocks it was −0.2232 to +0.0033. The result is too sensitive to the block size to conclude that a shorter window will work better in general.

Setting the mean to zero changed the average difference to −0.1145 basis points. The shorter window then scored better in 11 of 21 years.

A simple alternative uses the third largest loss in the preceding 250 observations. That is rank 248 in ascending order, the first rank at or above 99% of 250. Rank 249 uses the second largest. If each of 251 ranks were equally likely and there were no ties, a new loss would exceed those thresholds with probabilities of 3/251 and 2/251.

Both past-loss forecasts scored better than the 63-day normal forecast in 2022–25. Neither did in 2000–20.

</details>

## A window that ends one day late

With the original 250-day window, the euro’s loss exceeded the forecast **29 times in 1,023 days** from 2022 through 2025. At 99% coverage, about ten would be expected.

The closest call was **July 6, 2022**. The euro fell from &#36;1.0290 to &#36;1.0177, a loss of 1.0982%. Using only rates available through July 5, the model put the threshold at 1.0939%. The gap was just 0.42 basis points, calculated before rounding.

A spreadsheet can hide this breach. If the rolling calculation includes the loss **on the same row**, the window ends one observation too late. The loss helps set its own threshold.

| July 6 calculation | Threshold |
| --- | ---: |
| Previous 250 changes | 1.0939% |
| Drop the oldest change | 1.0943% |
| Include July 6 as well | 1.1078% |

Removing the oldest change left the loss above the threshold. Adding July 6 raised the threshold enough to hide the breach. It was the only day whose classification changed in four years.

It is possible to put the threshold above the July 6 loss using only earlier data. The model has to estimate the mean and volatility. A one-sided [prediction limit](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/predboun.htm) allows for that uncertainty. Under the same normal model, the limit based on the 250 changes through July 5 was **1.1028%**. The next day’s loss fell just below it.

The shifted window and the prediction limit flagged **exactly the same 28 dates**. Their thresholds differed on every one of the 1,023 days. To check a spreadsheet, look at the last input date and the threshold it produced. Even a perfect match between two lists of breaches can hide a timing error.

[Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp/blob/main/scripts/risk_backtest.py) uses the previous 250 changes and the original multiplier. The shifted calculation replaces the oldest change with the outcome.

<details>
<summary>Estimating the mean and volatility</summary>

Suppose daily losses are independent draws from one normal distribution. Subtract the average of the prior 250 losses from the next loss. The variance of that difference is 251/250 times the variance of one loss. Divide the difference by the sample standard deviation times the square root of 251/250. The result has a Student’s t distribution with 249 degrees of freedom.

This gives a one-sided 99% prediction limit at the sample mean plus **2.34609** sample standard deviations. With the original multiplier of 2.32635, the probability of a breach on any one date is about **1.053%** under those assumptions. That raises the expected count from 10.23 to 10.77. It leaves most of the gap to 29 unexplained.

The same daily changes enter many successive forecasts. The calculation above gives a probability for one date. It does not establish independent breaches across dates.

</details>

## The effect of including the loss

The original and shifted windows share 249 recent changes. Measured against those observations, the loss on July 6 was 2.335 standard deviations above the mean. That exceeds the usual 2.326 cutoff. Including the loss in the window has the same effect on the **decision** as raising the cutoff on the shared observations to 2.357.

The [derivation](#derivation-of-the-shifted-cutoff) applies to any set of 249 prior observations. Compared with those 249 alone, including the new loss can only reduce the number of breaches. Compared with the original 250, the count can move either way because a large observation may have dropped out.

## The order of the losses

Fourteen breaches came in 2022 and just one in 2023. The first forecasts of 2022 used a relatively quiet stretch of data. Daily changes had a standard deviation of 0.33% in the opening window and 0.64% during 2022.

The [frequency test](https://mateobodon.github.io/quant-pricer-cpp/md_docs_2Coverage.html) starts with a fixed probability. If each day independently had a 1% chance of a breach, about one in a million samples of 1,023 days would have at least 29. The rolling model sets a new threshold each day. A large loss can raise that threshold for the next 250 days.

To see how much the sequence matters, keep the 250 opening changes from 2021 in place. Mix the next 1,023 daily changes, including gains, across the four years. For every new sequence, recalculate each forecast from the preceding 250 changes and count the breaches.

In **3.1%** of these sequences, the count reached 29 or more. When the changes stayed within their original calendar years, the share rose to **13.4%**. The biggest shift came in 2022, where the average count rose from 8.9 to 11.8.

The counts in parentheses are the observed breaches. The other columns give the average after mixing daily changes across the four years or within each year.

| Year | Across | Within |
| --- | ---: | ---: |
| 2022 (14) | 8.9 | 11.8 |
| 2023 (1) | 5.1 | 2.8 |
| 2024 (9) | 5.1 | 6.8 |
| 2025 (5) | 5.1 | 4.4 |

Each comparison used 99,999 random sequences. The high count looks less unusual once each year keeps its own mix of gains and losses. The observed count prompted these comparisons, so the results are exploratory.

<details>
<summary>Starting history, sampling error and ties</summary>

A third comparison reorders all 1,273 changes, uses the first 250 as history and scores the rest. It changes both the starting history and the set of losses being predicted. Only 75 of 99,999 sequences (0.075%) reached 29 breaches.

Each sequence uses every daily change exactly once. The 99,999 draws are independent, so a sequence can appear more than once. Each comparison treats the sequences it allows as equally likely. The middle 95% of breach counts ran from 20 to 29 when mixing across years, 21 to 31 within years and 16 to 26 when mixing all 1,273 changes.

| Pool | Median | ≥ 29 |
| --- | ---: | ---: |
| Across | 24 | 3,137 |
| Within | 26 | 13,376 |
| All | 21 | 75 |

The last column includes 1,973, 6,983 and 60 ties respectively. The Monte Carlo standard errors for the three percentages are 0.055, 0.108 and 0.009 percentage points. They measure the variation from drawing a finite number of sequences.

For a one-sided [randomization test](https://pmc.ncbi.nlm.nih.gov/articles/PMC6405018/), count the observed sequence once alongside the random ones. Add one to each entry in the last column and divide by 100,000. The resulting p-values are 0.03138, 0.13377 and 0.00076.

</details>

## Rates and reproduction

The [European Central Bank](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) publishes indicative US dollar rates per euro. This study calculates changes, thresholds and scores from 7,167 rates between January 4, 1999 and December 29, 2026. It excludes interest and uses consecutive publications, so a weekend or holiday can separate two observations. A breach requires a loss strictly greater than the unrounded threshold.

Save [check.py](check.py) and [losses.html](losses.html) in one directory. With Python 3.10 or later, run these commands there.

```sh
python3 check.py --scores
python3 check.py --chart annual.svg
python3 check.py
```

The first command prints the six forecasts’ results for each period and calendar year. The second draws the annual comparison in a new file. The last checks the timing calculation on every date in 2022–25. All three use decimal arithmetic.

To compare both prediction methods with the shifted window, add `--limits limits.csv` to the last command. Use a new file name for each export. The loss and threshold columns are fractions, so a value of 0.01 means 1%.

Two more options use NumPy 1.22 or later.

- `--intervals` repeats the uncertainty estimates for average scores. It samples blocks with replacement, wraps them from the last date back to the first and trims each path to the original length.
- `--order` repeats all three sequence comparisons and checks the results against the frequency tables in `losses.html`. The original run used NumPy 2.5.0 and PCG64. Each comparison has its own seed in [the code](check.py).

<details>
<summary>Compare the source rates and the Quant Pricer report</summary>

Save the ECB’s [historical file](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip) alongside the study. The following command checks the entire rate series through December 29, 2026. The output contains just the changes needed for the original timing test, starting with the first change after January 13, 2021.

```sh
python3 check.py --archive eurofxref-hist.zip --returns returns.csv
```

Set `pricer` to the path of a [Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp) checkout. Use its reporting environment and unused output names.

```sh
python3 "$pricer/scripts/report.py" --returns-csv returns.csv \
    --alpha 0.99 --output-png losses.png --observations-csv daily.csv
python3 check.py --compare daily.csv
```

</details>

## Derivation of the shifted cutoff

Let $m$ and $s$ be the mean and sample standard deviation of the 249 shared losses. For a new loss $x$, write $d=x-m$. Adding $x$ changes the mean by $d/250$. The sum of squared deviations increases by $249d^2/250$, so the updated sample variance is

```math
s_+^2=\frac{248}{249}s^2+\frac{d^2}{250}.
```

With $z$ the standard normal 99th percentile, the shifted test counts a breach if

```math
\frac{249}{250}d>z s_+.
```

The right side is nonnegative. Restrict to $d>0$ before squaring. The coefficient on $d^2$ after rearranging is positive.

```math
a=\left(\frac{249}{250}\right)^2-\frac{z^2}{250}>0.
```

The shifted rule counts a breach precisely when $x>m+c s$, with

```math
c=z\sqrt{\frac{248}{249a}}\approx2.35685.
```

This equivalence concerns which side of the line the loss falls on. The line computed after adding the loss still depends on the loss itself. The algebra requires no distributional assumption.

The [project credits](../../README.md) describe Codex’s role in the follow-up calculations, graphics and software.
