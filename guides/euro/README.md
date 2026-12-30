# Euro losses and the timing of a risk forecast

The euro’s fall against the dollar exceeded a rolling 99% loss threshold on **29 of 1,023 days** from 2022 through 2025. A model with 99% coverage would average about ten such days. Fourteen came in 2022 and just one in 2023.

The closest call was **July 6, 2022**. The euro fell from &#36;1.0290 to &#36;1.0177, a loss of 1.0982%. Using only rates available through July 5, the model put the threshold at 1.0939%. The gap was just 0.42 basis points, calculated before rounding.

[Download the interactive study](losses.html) on GitHub. Choose **Download raw file**, or **More file actions → Download** on a phone. Open the saved file in a browser. Select any of the 29 days to compare its loss with the threshold available in advance. You can also export all 1,023 forecasts.

## A window that ends one day late

For each daily forecast, take the previous 250 changes in the dollar value of one euro. A fall of 1% counts as a loss of 1%. A gain of 1% counts as a loss of −1%. The model assumes that losses follow a normal distribution. Its 99th percentile lies about 2.32635 sample standard deviations above the mean loss. The calculation keeps the full precision of the cutoff.

It is easy to calculate a rolling average and compare it with the loss **on the same row**. That window ends one observation too late. The forecast now includes the very loss it is supposed to anticipate.

| July 6 calculation | Threshold |
| --- | ---: |
| Previous 250 changes | 1.0939% |
| Drop the oldest change | 1.0943% |
| Include July 6 as well | 1.1078% |

Removing the oldest change left the loss above the threshold. Adding July 6 raised the threshold enough to hide the breach. It was the only day whose classification changed in the four years.

This timing comparison came after the original test. [Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp/blob/main/scripts/risk_backtest.py) uses the previous 250 returns. The shifted window illustrates what happens if you include today’s return.

## The largest gap

On November 6, 2024, the euro fell 1.85% against a threshold of 0.82%. The gap was just over one percentage point. That loss still counted under either calculation.

| Year | Days | Breaches |
| --- | ---: | ---: |
| 2022 | 257 | 14 |
| 2023 | 255 | 1 |
| 2024 | 256 | 9 |
| 2025 | 255 | 5 |

A 99% threshold concerns frequency. It says nothing about the size of a loss once the threshold is crossed.

## The effect of including the loss

Both windows contain the same 249 recent changes. Measured against those observations, the loss on July 6 was 2.335 standard deviations above the mean. That exceeds the usual 2.326 cutoff. Including the loss in the window has the same effect on the **decision** as raising the cutoff on the shared observations to 2.357.

The [derivation](#derivation-of-the-shifted-cutoff) applies to any set of 249 prior observations. Compared with those 249 alone, including the new loss can only reduce the number of breaches. Compared with the original 250, the count can move either way because a large observation may have dropped out.

## Rates and reproduction

The [European Central Bank](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) supplies daily reference rates in US dollars per euro. The study calculates simple changes between consecutive publication dates, with no interest income or trading costs. The reference rates are indicative. A holiday or weekend can leave more than one calendar day between observations.

The first rate is January 13, 2021. The first 250 changes supply the history for January 3, 2022. Each subsequent forecast moves forward one observation through December 31, 2025. The comparison uses a strict inequality before rounding.

Download [check.py](check.py) and [losses.html](losses.html) into one directory. Run `python3 check.py` there with Python 3.10 or later. It reads the rates inside the study and checks the window identity for every date using decimal arithmetic.

To compare the observations with the ECB’s current [historical file](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip), place that ZIP in the same directory and run the following command.

```sh
python3 check.py --archive eurofxref-hist.zip --returns returns.csv
```

The program checks only the selected dates and writes a new returns file. To compare every daily forecast with [Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp), set `pricer` to the path of a current checkout. Use its reporting environment and an unused output name.

```sh
python3 "$pricer/scripts/report.py" --returns-csv returns.csv \
    --alpha 0.99 --output-png losses.png --observations-csv daily.csv
python3 check.py --compare daily.csv
```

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
