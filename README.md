# Mateo Bodon

I study applied mathematics at Yale and maintain two libraries for pricing options and testing investment strategies. My [portfolio](https://mateobodon.com/) also covers [satellite imagery](https://mateobodon.com/work/remote-sensing) and [a magnetic case for a split keyboard](https://mateobodon.com/work/corne).

## Option pricing and portfolio risk

**[Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp)** is a C++ options library with Python bindings. An earlier simulation priced a $4.10 knock-out call at just over a cent. The adjustment for sampling noise should have averaged to zero. Applying it only to paths that avoided the barrier [turned the call payoff into a put payoff](https://mateobodon.com/work/quant-pricer).

A separate [hedge error](https://github.com/MateoBodon/quant-pricer-cpp/commit/fd52fa42d2c198630743f16e3406598610ee8f29) left the option price unchanged. At zero volatility, the code used the forward price to value the call and today’s stock price to calculate its delta. [Compare delta with full repricing](https://mateobodon.github.io/quant-pricer-cpp/docs/images/zero-volatility.html).

**[Microalpha](https://github.com/MateoBodon/microalpha)** is a Python backtesting engine. In a [U.S. equity backtest](https://mateobodon.com/work/microalpha) from January 2017 through September 2025, a daily rule cut stock exposure when volatility rose. The bars show each month’s largest decline from the portfolio’s running high. A fixed mix of stocks and cash provides the benchmark.

[![Each bar shows the deepest drawdown that month. The daily rule was 15.3% below its peak on December 24, 2018. The fixed mix was 22.4% below its peak on March 23, 2020.](guides/drawdowns.svg)](https://mateobodon.com/work/microalpha)

The fixed mix was closer to its previous peak on December 24, 2018. The daily rule was closer on March 23, 2020. Both targeted 10% annual volatility. Only the rule paid modeled costs. Its advantage in risk-adjusted returns remains uncertain.

## Learning from Prices

My [preprint](https://doi.org/10.21203/rs.3.rs-10743822/v1) studies how quickly the weights on a signal and on expected supply settle down in a model by Francesca Bastianello and Paul Fontanier. One formula in my reproduction paired weights from different steps. In one case the corrected formula met a 1% error limit from update 590 through 1,000. The old formula took until update 938. The table reports 1,000 for both because it skips from 500 to 1,000.

The [offline guide](guides/convergence.html) compares every update with the twelve starts in the table. A [follow-up calculation](guides/persistence.md) shows how the choice of scale changes the answer. In one setting the error stayed within 5% of the largest stationary weight from update 132. Requiring each weight to come within 5% of its own stationary value took until update 1,912.

[The original error](https://mateobodon.com/work/learning-from-prices) · [Corrected tables and code](https://github.com/MateoBodon/learning-from-prices-reproduction) · [Other papers](https://mateobodon.com/#research)

## Satellite imagery and mine production

I coauthored a [Tearline study of three copper and cobalt mines](https://www.nga.mil/assets/files/2025_Tearline_Yearbook_web.pdf#page=39) in the Democratic Republic of the Congo. At Kisanfu, our team identified six new tanks that separate solids from liquid during processing.

A separate [comparison of the mine’s reported output](guides/kisanfu/README.md) shows how daily cobalt production rose in the last quarter of 2024 while cobalt per tonne of copper fell.

<details>
<summary>Research notes and offline tools</summary>

- [Treasury yields](guides/treasury/README.md) — The ten-year yield barely changed between two September dates. Its spreads against the two-year and three-month yields both reversed sign.
- [Large yield changes](guides/treasury/cutoffs/README.md) — Five daily rises in the seven-year yield exceeded 16 basis points in 2024. Only two exceeded 17. The other three landed on the cutoff.
- [Covariance matrices](guides/treasury/covariance/README.md) — A change to one variance passes every check on pairs and triples of yields. Four maturities expose the error.
- [Early exercise](guides/exercise/README.md) — Hold the forward price and discount factor fixed in a two-step tree. A European model can match three American puts to within a cent each. Adding the $145.45 strike forces an error above 81.8 cents.
- [Wheat and drought](guides/wheat/README.md) — The gap in drought exposure between wheat classes nearly disappears when both get the same county weights.
- [Near-infrared imagery](guides/infrared/README.md) — Color improved on an infrared-only network in five of 24 regions.

[Rebuild the drawdown chart](guides/drawdowns.py) with an authorized copy of the [Microalpha report](https://mateobodon.github.io/microalpha/reproducibility/). The study attributes the market and cash returns to the Kenneth R. French Data Library.

For offline use, download the [learning grid](guides/convergence.html) or the [risk comparison](guides/risk.html) and open the file in a browser. On phones, choose **More file actions → Download**. The [grid checker](guides/verify_grid.py) compares the listed starts and stability labels with the source tables.

</details>

<details>
<summary>Contributions</summary>

I reviewed and approved every result in [version 1.0.3-dev.2 of the reproduction](https://github.com/MateoBodon/learning-from-prices-reproduction/tree/9cc1f676775f146569219a4ef8f382282cefc03a). I worked on four-band imagery at Yale and contributed to a team wheat outlook. The infrared and crop comparisons here are separate projects. Codex corrected the barrier, hedge and learning calculations, derived the stopping rule and the put bounds and checked the backtest estimates. It also ran the public-data studies and prepared the charts, research notes and offline tools.

</details>
