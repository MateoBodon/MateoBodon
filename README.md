# Mateo Bodon

I study applied mathematics at Yale and maintain two libraries for pricing options and testing investment strategies. My [portfolio](https://mateobodon.com/) also covers [satellite imagery](https://mateobodon.com/work/remote-sensing) and [a magnetic case for a split keyboard](https://mateobodon.com/work/corne).

## Option pricing

**[Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp)** is a C++ options library with a Python interface. At a stock price of 100, an earlier version priced a [barrier put](https://github.com/MateoBodon/quant-pricer-cpp/blob/9985f9e8215b3608449f7bd8d19aabfc76036231/docs/product/BARRIER_PUT.md) correctly to the cent but reported a delta of **−0.602** instead of **+0.100**. A holder using that delta to hedge would buy stock when the correct hedge called for selling it.

[Keep the price at 100 and change the stock’s history](https://mateobodon.github.io/quant-pricer-cpp/docs/images/barrier-put.html). The put activates when the stock touches 120. Before the first hit, a rise makes activation more likely, so the put can gain value. If the stock has already reached 120 and returned to 100, the put behaves like an ordinary put. Its delta is **−0.496**.

## Portfolio risk

**[Microalpha](https://github.com/MateoBodon/microalpha)** is a Python backtesting engine. In a [U.S. stock backtest](https://mateobodon.com/work/microalpha), two portfolios aimed for 10% annual volatility. One kept 62.5% in stocks based on volatility from 2010 through 2016. The other adjusted its exposure each day using the previous 21 trading sessions.

The daily rule reached its worst drawdown on December 24, 2018, when it was **15.3%** below its peak. The fixed mix was down 13.0% that day. Its worst drawdown came on March 23, 2020, at **22.4%**. Each bar shows the deepest decline that month from the portfolio’s running high.

[![Each bar shows the deepest drawdown that month. The daily rule was 15.3% below its peak on December 24, 2018. The fixed mix was 22.4% below its peak on March 23, 2020.](guides/drawdowns.svg)](https://mateobodon.com/work/microalpha)

From January 2017 through September 2025, the daily rule earned more even though it was the only portfolio charged for trading. Charging both portfolios to rebalance barely changed the gap.

[Starting in 2018](https://mateobodon.github.io/microalpha/timing/) reversed the return ranking. Through September 2025 the fixed mix earned **10.37% a year** against **9.82%** for the daily rule. The daily rule still had the smaller drawdown.

## Learning from Prices

My [preprint](https://doi.org/10.21203/rs.3.rs-10743822/v1) studies how quickly the weights on a signal and on expected supply settle down in a model by Francesca Bastianello and Paul Fontanier. My original calculation mistakenly paired weights from different rounds.

In one example, the corrected rule first met a 1% error limit at round 586. It slipped outside the limit twice before staying within it from **590** through 1,000. The earlier formula took until **938**. My table allowed only twelve starting rounds, with none between 500 and 1,000. It would report **1,000** for both.

[Compare the two formulas](https://mateobodon.com/work/learning-from-prices) · [Corrected tables and code](https://github.com/MateoBodon/learning-from-prices-reproduction) · [Other papers](https://mateobodon.com/#research)

## Satellite imagery and mine production

I coauthored a [Tearline study of three copper and cobalt mines](https://www.nga.mil/assets/files/2025_Tearline_Yearbook_web.pdf#page=39) in the Democratic Republic of the Congo. At Kisanfu, our team identified six new tanks that separate solids from liquid during processing. The [production figures](guides/kisanfu/README.md) show why rising cobalt output can coincide with less cobalt per tonne of copper.

I also worked on four-band satellite imagery at Yale. In a separate [test on public Sentinel-2 data](guides/infrared/clipping.md), the training code’s reflectance limits erased a difference between two nearby pixels. Their vegetation indices were **−0.043** and **+0.027**. Recomputing the index from the capped reflectance values gave **+0.250** for both.

<details>
<summary>Research notes and downloads</summary>

- **Options** · [A call priced like a put](https://mateobodon.com/work/quant-pricer), [delta at zero volatility](https://mateobodon.github.io/quant-pricer-cpp/docs/images/zero-volatility.html), [implied volatility from a rounded quote](https://mateobodon.github.io/quant-pricer-cpp/docs/images/implied-volatility.html), [an independent price for an Asian call](https://mateobodon.github.io/quant-pricer-cpp/md_docs_2Asian.html) and [the value of early exercise](guides/exercise/README.md).
- **Market risk** · [Forecasts of euro losses](guides/euro/README.md). With a shorter volatility window, losses exceeded the 99% threshold less often in 2024. The average overshoot rose from 29 to 37 basis points.
- **Treasury yields** · [Two measures of inversion](guides/treasury/README.md), [moving a cutoff by one basis point](guides/treasury/cutoffs/README.md) and [a covariance error that only appears across four maturities](guides/treasury/covariance/README.md).
- **Wheat and drought** · The gap in drought exposure between two wheat classes nearly disappears when [each uses the same county weights](guides/wheat/README.md).
- **Satellite imagery** · The [four-band model](guides/infrared/README.md) beat the infrared-only model in five of 24 regions. With the architecture held fixed, restoring color lowered error in seven.
- **Learning from Prices** · [How the scale of the error changes the convergence time](guides/persistence.md).

[Rebuild the drawdown chart](guides/drawdowns.py) with an authorized copy of the [Microalpha report](https://mateobodon.github.io/microalpha/reproducibility/). The study attributes the market and cash returns to the Kenneth R. French Data Library.

For offline use, download the [learning grid](guides/convergence.html) or the [risk comparison](guides/risk.html) and open the file in a browser. On phones, choose **More file actions → Download**. The [grid checker](guides/verify_grid.py) compares the listed starts and stability labels with the source tables.

</details>

<details>
<summary>Contributions</summary>

I reviewed and approved every result in [version 1.0.3-dev.2 of the reproduction](https://github.com/MateoBodon/learning-from-prices-reproduction/tree/9cc1f676775f146569219a4ef8f382282cefc03a). I worked on four-band imagery at Yale and contributed to a team wheat outlook. The satellite and crop calculations here use separate public data.

Codex corrected the option pricing, hedging and learning calculations and derived the stopping rule and the put bounds. It tested how the backtest changed with trading costs, execution dates and the starting year. It also ran the public-data studies and prepared the charts, research notes and offline tools.

Contains modified Copernicus Sentinel data 2020.

</details>
