# Mateo Bodon

I study applied mathematics at Yale. I maintain [Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp), a C++ options library with Python bindings, and [Microalpha](https://github.com/MateoBodon/microalpha), a Python backtesting engine.

[Portfolio](https://mateobodon.com/) · [Research](https://mateobodon.com/#research) · [Corne cases](https://mateobodon.com/work/corne)

## Which part of the yield curve inverted?

The ten-year Treasury yield was **3.83%** on September 30, 2022, and **3.81%** on the same date in 2024. The two shorter yields traded places around it.

[![U.S. Treasury par yields on September 30, 2022 and 2024. The two-year fell from 4.22% to 3.66%, the ten-year edged down from 3.83% to 3.81%, and the three-month rose from 3.33% to 4.73%.](guides/treasury/september.svg)](https://mateobodon.com/risk-lab?date=2024-09-30)

Subtract the two-year yield from the ten-year, then try the three-month instead. The two spreads had opposite signs on **233 of 998 dates** from 2022 through 2025. On 120 of those dates, both spreads were at least ten basis points from zero.

[Explore the daily yields](https://mateobodon.com/risk-lab?date=2022-09-30) · [Reproduce the comparison](guides/treasury/README.md)

## Pricing and risk

**[When a price check misses a hedge error](https://mateobodon.com/work/quant-pricer)**

A call can finish in the money even when volatility is zero and the stock starts below the strike. The old code priced the call using the forward but checked today’s stock price to decide whether delta was zero. [The correction](https://github.com/MateoBodon/quant-pricer-cpp/commit/fd52fa42d2c198630743f16e3406598610ee8f29) uses the forward for both decisions.

In a two-year tree, an expiry-only model can get within a cent of three put prices that include the right to exercise early. [One more strike exposes the mistake](guides/exercise/README.md).

**[What a fixed mix of stocks and cash bought](https://mateobodon.com/work/microalpha)**

In a U.S. backtest from January 2017 through September 2025, the worst loss from a peak was 34.22% for the market, 22.38% for a fixed mix and 15.31% for the volatility rule. The rule earned less than the market. The comparison with the fixed mix leaves a timing advantage uncertain. Only the rule paid modeled costs.

**[Can you change just one variance?](guides/treasury/covariance/README.md)**

Substitute the 2024 variance of daily changes in the two-month Treasury yield into the 2023 covariance matrix. Every pair and every group of three looks possible. Seven groups of four imply a negative variance.

## Research

- **[Learning from Prices](https://mateobodon.com/work/learning-from-prices).** A formula in my [preprint](https://doi.org/10.21203/rs.3.rs-10743822/v1) paired coefficients from different updates. Aligning them changed 13,125 of 32,400 timing results. The same 1,833 settings remained unstable. [Corrected tables and code](https://github.com/MateoBodon/learning-from-prices-reproduction)
- **[Auction fees](https://mateobodon.com/work/auction-fees).** In my two-bidder model, two fees can give an auction the same 50% chance of success. At the lower fee, auctions with one entrant account for all those successes. The higher fee needs some auctions with both bidders to succeed.
- **[Treasury scarcity](https://mateobodon.com/work/collateral).** In my collateral model, a fund can use fewer bills per unit and still raise total demand when investors buy more units.
- **[Wheat and drought](guides/wheat/README.md).** In four states, drought in March 2026 overlapped 80% of the winter wheat area on USDA’s 2025 crop map and 25% of spring wheat and durum. Weighting both groups by each county’s total mapped wheat cuts the gap to 0.89 percentage points.
- **[Satellite imagery](https://mateobodon.com/work/remote-sensing).** I worked on four-band imagery at Yale. A separate [study of public Sentinel-2 data](guides/infrared/pairs.md) found 4,444 pairs of pixels with identical recorded color. Their infrared readings differed in 4,388 pairs.

<details>
<summary>Contributions and offline guides</summary>

My original work and collaborators are described in the project notes. I contributed to the team’s wheat outlook. Codex carried out the Treasury, satellite and wheat map studies, implemented the hedge and learning corrections, checked the risk estimates and built the guides.

For an offline copy, use **Download raw file** on [the learning grid](guides/convergence.html) or [the risk comparison](guides/risk.html), then open the file in a browser. The [grid checker](guides/verify_grid.py) compares every entry with the source tables.

</details>
