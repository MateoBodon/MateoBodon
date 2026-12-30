# Mateo Bodon

I study applied mathematics at Yale and maintain two libraries for pricing options and testing investment strategies. My [portfolio](https://mateobodon.com/) also covers [satellite imagery](https://mateobodon.com/work/remote-sensing) and [a magnetic case for a split keyboard](https://mateobodon.com/work/corne).

## Option pricing and portfolio risk

**[Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp)** prices options in C++ and exposes the same routines in Python. The simulator used to apply a control variate only to paths that survived a barrier. For one [knock-out call](https://github.com/MateoBodon/quant-pricer-cpp/blob/main/docs/Validation.md#knock-out-calls-and-the-stock-control), that adjustment turned the payoff into a put. On the same paths, removing it raised the estimate from a penny to **&#36;4.03**, within one standard error of the **&#36;4.10** analytic price.

In a [study of euro losses](guides/euro/README.md) using European Central Bank rates, shortening the volatility window from 250 days to 63 reduced the number of breaches in 2024. The average gap on breach days rose from 29 to 37 basis points, enough to make the forecast worse. The reverse happened in 2023.

**[Microalpha](https://github.com/MateoBodon/microalpha)** is a Python backtesting engine. In a [U.S. equity backtest](https://mateobodon.com/work/microalpha) from January 2017 through September 2025, two portfolios targeted 10% annual volatility. One kept 62.5% in stocks, based on volatility from 2010 through 2016. The other adjusted its position each day using the previous 21 sessions.

Over the full period, the daily rule’s worst drawdown was 15.3%, compared with 22.4% for the fixed mix. In December 2018 the fixed mix held up better. Each bar shows the deepest decline that month from the portfolio’s running high.

[![Each bar shows the deepest drawdown that month. The daily rule was 15.3% below its peak on December 24, 2018. The fixed mix was 22.4% below its peak on March 23, 2020.](guides/drawdowns.svg)](https://mateobodon.com/work/microalpha)

The daily rule held 44% in stocks on December 24, 2018 and just 12% on March 23, 2020. Only the daily rule paid modeled trading costs. Its advantage in risk-adjusted returns remains uncertain.

## Learning from Prices

My [preprint](https://doi.org/10.21203/rs.3.rs-10743822/v1) studies how quickly the weights on a signal and on expected supply settle down in a model by Francesca Bastianello and Paul Fontanier. An error in my reproduction combined weights from different rounds.

In one case, the corrected rule met a 1% error limit for the first time at round 586. It slipped back outside the limit twice before staying within it from **590** through 1,000. The earlier formula took until **938**. My preprint lists no starts between 500 and 1,000, so applying its rule gives 1,000 for both.

The [offline guide](guides/convergence.html) compares every update with the twelve starting rounds in the preprint. A [follow-up calculation](guides/persistence.md) shows how the choice of scale changes the answer. In one setting the error stayed within 5% of the largest stationary weight from update 132. Requiring each weight to come within 5% of its own stationary value took until update 1,912.

[The original error](https://mateobodon.com/work/learning-from-prices) · [Corrected tables and code](https://github.com/MateoBodon/learning-from-prices-reproduction) · [Other papers](https://mateobodon.com/#research)

## Satellite imagery and mine production

I coauthored a [Tearline study of three copper and cobalt mines](https://www.nga.mil/assets/files/2025_Tearline_Yearbook_web.pdf#page=39) in the Democratic Republic of the Congo. At Kisanfu, our team identified six new tanks that separate solids from liquid during processing.

The [mine’s production figures](guides/kisanfu/README.md) show that daily cobalt output rose in the last quarter of 2024. Copper output grew faster, so cobalt per tonne of copper fell.

In a [Sentinel-2 image](guides/infrared/clipping.md), one pixel had higher reflectance in red than in near infrared. About 32 metres away, the order reversed. The training code’s clipping rule gave both pixels identical values in all four bands.

<details>
<summary>Research notes and offline tools</summary>

- [Option hedges](https://mateobodon.github.io/quant-pricer-cpp/docs/images/zero-volatility.html) — Move the stock price across the exercise boundary to see where the hedge breaks down.
- [Implied volatility](https://mateobodon.github.io/quant-pricer-cpp/docs/images/implied-volatility.html) — For one seven-day call, rounding to cents gives the same quote at 0% and 20% volatility.
- [Treasury yields](guides/treasury/README.md) — The ten-year yield barely changed between two September dates. Its spreads against the two-year and three-month yields both reversed sign.
- [Large yield changes](guides/treasury/cutoffs/README.md) — Five daily rises in the seven-year yield exceeded 16 basis points in 2024. Only two exceeded 17. The other three landed on the cutoff.
- [Covariance matrices](guides/treasury/covariance/README.md) — A change to one variance passes every check on pairs and triples of yields. Four maturities expose the error.
- [Early exercise](guides/exercise/README.md) — Hold the forward price and discount factor fixed in a two-step tree. A European model can match three American puts to within a cent each. Adding the $145.45 strike forces an error above 81.8 cents.
- [Wheat and drought](guides/wheat/README.md) — The gap in drought exposure between wheat classes nearly disappears when both get the same county weights.
- [Infrared reconstruction](guides/infrared/README.md) — Adding color reduced error in five of 24 test regions.

[Rebuild the drawdown chart](guides/drawdowns.py) with an authorized copy of the [Microalpha report](https://mateobodon.github.io/microalpha/reproducibility/). The study attributes the market and cash returns to the Kenneth R. French Data Library.

For offline use, download the [learning grid](guides/convergence.html) or the [risk comparison](guides/risk.html) and open the file in a browser. On phones, choose **More file actions → Download**. The [grid checker](guides/verify_grid.py) compares the listed starts and stability labels with the source tables.

</details>

<details>
<summary>Contributions</summary>

I reviewed and approved every result in [version 1.0.3-dev.2 of the reproduction](https://github.com/MateoBodon/learning-from-prices-reproduction/tree/9cc1f676775f146569219a4ef8f382282cefc03a). I worked on four-band imagery at Yale and contributed to a team wheat outlook. The satellite and crop calculations here use separate public data. Codex corrected the barrier, hedge and learning calculations, derived the stopping rule and the put bounds and checked the backtest estimates. It also ran the public-data studies and prepared the charts, research notes and offline tools.

Contains modified Copernicus Sentinel data 2020.

</details>
