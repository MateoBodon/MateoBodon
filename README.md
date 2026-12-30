# Mateo Bodon

I study applied mathematics at Yale. I maintain [Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp) for pricing options and [Microalpha](https://github.com/MateoBodon/microalpha) for testing trading strategies. My [portfolio](https://mateobodon.com/) also covers [satellite imagery](https://mateobodon.com/work/remote-sensing) and [a magnetic case for a split keyboard](https://mateobodon.com/work/corne).

## Option pricing

An earlier version of Quant Pricer priced a [barrier put](https://github.com/MateoBodon/quant-pricer-cpp/blob/9985f9e8215b3608449f7bd8d19aabfc76036231/docs/product/BARRIER_PUT.md) correctly to the cent but gave the wrong direction for the hedge. At a stock price of $100, the C++ solver reported a delta of **−0.602** instead of **+0.100**. To offset the risk of holding one put, you would have bought stock when you needed to sell it.

[Keep the stock at $100 and change its history](https://mateobodon.github.io/quant-pricer-cpp/docs/images/barrier-put.html). The put activates when the stock touches $120. Before the first hit, a rise makes activation more likely, so the put can gain value. If the stock has already reached $120 and returned to $100, the option behaves like an ordinary put. Its delta is **−0.496**.

## Portfolio risk

Microalpha’s Python engine tracks orders, fills and positions. It can value a holding at the last known price, but an order must [wait for a fresh quote](https://mateobodon.github.io/microalpha/architecture/#trace-one-decision) in that stock.

A separate [U.S. stock backtest](https://mateobodon.com/work/microalpha) compared two ways to target 10% annual volatility. One portfolio kept 62.5% in stocks based on volatility from 2010 through 2016. The other adjusted its exposure each day using the previous 21 trading sessions.

The daily rule’s worst drawdown came on December 24, 2018, when it was **15.3%** below its peak. The fixed mix was down 13.0% that day. Its worst drawdown came on March 23, 2020, at **22.4%**. Each bar shows the deepest decline that month from the portfolio’s running high.

[![Each bar shows the deepest drawdown that month. The daily rule was 15.3% below its peak on December 24, 2018. The fixed mix was 22.4% below its peak on March 23, 2020.](guides/drawdowns.svg)](https://mateobodon.com/work/microalpha)

From January 2017 through September 2025, the daily rule earned more. The original backtest charged only that portfolio to trade. Charging both portfolios to rebalance barely changed the gap.

[Starting in 2018](https://mateobodon.github.io/microalpha/timing/) reversed the return ranking. Through September 2025 the fixed mix earned **10.37% a year** against **9.82%** for the daily rule. The daily rule still had the smaller drawdown.

## Learning from Prices

In my [preprint](https://doi.org/10.21203/rs.3.rs-10743822/v1), I found a fixed point of a pricing rule that fails to clear the market. At the benchmark in Francesca Bastianello and Paul Fontanier’s model, the [weight on expected supply](https://github.com/MateoBodon/learning-from-prices-reproduction/blob/e1d487eda8b6585df629a561303a98cdaa97e621/RESULTS.md#the-weight-on-expected-supply) should be 0.138. A routine in their replication files uses a different denominator and returns 0.095. The code that draws their figures never uses that output.

I also studied how quickly the weights in the price rule settle down. My original calculation paired weights from different rounds. In one example, the corrected formula first met a 1% error limit at round 586. It slipped outside the limit twice before staying within it from **590** through 1,000. The earlier formula took until **938**. My table skips from round 500 to 1,000, so it would report **1,000** for both.

[Compare the two formulas](https://mateobodon.com/work/learning-from-prices) · [Corrected tables and code](https://github.com/MateoBodon/learning-from-prices-reproduction) · [Other papers](https://mateobodon.com/#research)

## Satellite imagery and mine production

I coauthored a [Tearline study of three copper and cobalt mines](https://www.nga.mil/assets/files/2025_Tearline_Yearbook_web.pdf#page=39) in the Democratic Republic of the Congo. At Kisanfu, our team identified six new tanks that separate solids from liquid during processing. The [production figures](guides/kisanfu/README.md) show why rising cobalt output can coincide with less cobalt per tonne of copper.

At Yale’s Seto Lab I paired Sentinel-2 satellite images with aerial photographs from the National Agriculture Imagery Program. I helped adapt DiT-SR to handle four bands, including near-infrared.

In a separate [test on public Sentinel-2 data](guides/infrared/clipping.md), two nearby pixels had vegetation indices of **−0.043** and **+0.027**. The training code caps red reflectance at 30% and near-infrared reflectance at 50%. Applying those limits gave **+0.250** for both pixels.

<details>
<summary>Research notes and downloads</summary>

- **Options** · [A call priced like a put](https://mateobodon.com/work/quant-pricer), [delta at zero volatility](https://mateobodon.github.io/quant-pricer-cpp/docs/images/zero-volatility.html), [implied volatility from a rounded quote](https://mateobodon.github.io/quant-pricer-cpp/docs/images/implied-volatility.html), [an independent price for an Asian call](https://mateobodon.github.io/quant-pricer-cpp/md_docs_2Asian.html) and [the value of early exercise](guides/exercise/README.md).
- **Euro losses** · The euro fell more than the 99% forecast allowed on [29 of 1,023 reporting days](https://mateobodon.github.io/quant-pricer-cpp/md_docs_2Coverage.html). In 2024 a [shorter volatility window](guides/euro/README.md) cut the number of breaches from nine to eight, but the average overshoot rose from 29 to 37 basis points.
- **Treasury yields** · [Two measures of inversion](guides/treasury/README.md), [moving a cutoff by one basis point](guides/treasury/cutoffs/README.md) and [a covariance error that only appears across four maturities](guides/treasury/covariance/README.md).
- **Wheat and drought** · The gap in drought exposure between two wheat classes nearly disappears when [each uses the same county weights](guides/wheat/README.md).
- **Satellite imagery** · In a [study with different networks](guides/infrared/README.md), the four-band model beat the infrared-only model in five of 24 regions. With the architecture held fixed, restoring color lowered error in seven.
- **Learning from Prices** · [How the scale of the error changes the convergence time](guides/persistence.md).

[Rebuild the drawdown chart](guides/drawdowns.py) with an authorized copy of the [Microalpha report](https://mateobodon.github.io/microalpha/reproducibility/). The study attributes the market and cash returns to the Kenneth R. French Data Library.

For offline use, download the [learning grid](guides/convergence.html) or the [risk comparison](guides/risk.html) and open the file in a browser. On phones, choose **More file actions → Download**. The [grid checker](guides/verify_grid.py) compares the listed starts and stability labels with the source tables.

</details>

<details>
<summary>Contributions</summary>

I reviewed and approved every result in [version 1.0.3-dev.2 of the reproduction](https://github.com/MateoBodon/learning-from-prices-reproduction/tree/9cc1f676775f146569219a4ef8f382282cefc03a). I contributed to a team wheat outlook. The crop comparison here uses separate public data. The satellite experiments compare other networks and do not measure the Yale model’s accuracy.

Codex corrected the option pricing, hedging and learning calculations and derived the stopping rule and the put bounds. It tested how the backtest changed with trading costs, execution dates and the starting year. It also ran the public-data studies, developed the exact loss tests and prepared the charts, research notes and offline tools.

Contains modified Copernicus Sentinel data 2020.

</details>
