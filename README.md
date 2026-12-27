# Mateo Bodon

I study applied mathematics at Yale. I work on pricing, market data and
numerical methods. One question I keep coming back to is how a calculation
can pass its tests and still give the wrong answer.

[Portfolio](https://mateobodon.com/) · [Two-asset risk lab](https://mateobodon.com/risk-lab) · [Magnetic keyboard cases](https://mateobodon.com/work/corne)

## Can a correct price give you the wrong hedge?

A stock trades at 98. A call with a strike of 100 costs 1.90. If the stock
rises by a dollar, what happens to the call?

With a year left, zero volatility, a 5% rate and a 1% dividend yield, the
call gains about **99 cents**. The old code got both prices right but
reported a delta of zero. The missing test was simple. Compare the reported
delta with the change in the discounted payoff.

<img src="https://raw.githubusercontent.com/MateoBodon/quant-pricer-cpp/032cb979daad5b6b50f3c40934f22c8e1b48d12a/docs/images/forward-boundary.svg" alt="Zero-volatility call value starts rising at a spot of 96.08. At 98 the slope is 0.99005." width="544">

I maintain the [C++20 library and Python bindings](https://github.com/MateoBodon/quant-pricer-cpp/tree/032cb979daad5b6b50f3c40934f22c8e1b48d12a).
On the corrected branch, failures away from the exercise boundary fell
from 248 to zero in 448 targeted cases. The [v0.4.0 timings](https://github.com/MateoBodon/quant-pricer-cpp/blob/032cb979daad5b6b50f3c40934f22c8e1b48d12a/docs/product/DERIVATIVES_SYSTEM_HUB.md)
describe the earlier release.

[Move the stock price](https://mateobodon.com/work/quant-pricer) · [Check the calculation](https://github.com/MateoBodon/quant-pricer-cpp/blob/032cb979daad5b6b50f3c40934f22c8e1b48d12a/docs/product/DETERMINISTIC_GREEKS.md) · [Test a deliberate nine-hour error in vega](https://github.com/MateoBodon/quant-pricer-cpp/blob/032cb979daad5b6b50f3c40934f22c8e1b48d12a/docs/product/FRACTIONAL_VEGA.md)

## Learning from Prices

A formula in my [September preprint](https://doi.org/10.21203/rs.3.rs-10743822/v1)
paired a starting weight with a weight from the next update. Aligning the
two changed **13,125 of 32,400** answers about the first listed update
from which the path stays within tolerance through update 1,000. The same 1,833 of 8,100 settings remain unstable. The
[reading note](https://mateobodon.com/work/finite-learning-v1) shows how
to read Figure 2 and Appendix B alongside the corrected calculation.

[Look up any setting](https://mateobodon.com/work/learning-from-prices) · [Rebuild the tables](https://github.com/MateoBodon/learning-from-prices-reproduction/tree/f67344e3146c8ff1bb588f06d9c1719d64636ec7) · [Trace the first update](https://github.com/MateoBodon/learning-from-prices-reproduction/blob/f67344e3146c8ff1bb588f06d9c1719d64636ec7/docs/PARTIAL_ORBIT.md)

## Microalpha

A backtest can charge the wrong commission, hash the resulting ledger
and pass every file check. A replay that recalculates costs caught all
16 altered copies of a synthetic ledger after their hashes were updated.

In a simulation from January 2017 through September 2025, targeting
volatility cut the worst drawdown from 34.22% to 15.31%. It also earned
less than the market. Could holding less stock have done much the same
thing? Against a fixed allocation, the difference in Sharpe ratios
computed after subtracting cash returns was 0.122. A paired 95% bootstrap interval ran from −0.240 to +0.478 with blocks
averaging 15 trading days. The interval includes zero.

[Replay a trading day](https://mateobodon.com/work/microalpha) · [Check the Python engine](https://github.com/MateoBodon/microalpha/tree/6c1e66a930d97962910aaad5caa0582702ef3d9e) · [Inspect the assumptions](https://github.com/MateoBodon/microalpha/blob/6c1e66a930d97962910aaad5caa0582702ef3d9e/docs/market-case.md)

## Three other questions

- [How can two fees give a 50% chance of success?](https://mateobodon.com/work/auction-fees) One relies on a single entrant. The other covers the losses in some auctions with two entrants. [Auction calculation](https://github.com/MateoBodon/auction-fee-financing-reproduction/tree/311b5c0c10d9a50f37149785285ff8605dcdd8a2)
- [Can saving bills make them scarcer?](https://mateobodon.com/work/collateral) A fund uses fewer Treasury bills per unit. Investors buy more units. [Clearing equations](https://github.com/MateoBodon/collateral-eligibility-reproduction/tree/4ef06629b6367c2d55efc2c83bf6bf2247ae50a2)
- [Which magnets do two accessories share?](https://mateobodon.com/work/corne) A travel cover and a wrist rest snap onto the same keyboard shell. Six positions on each half serve both. [Corne files and design credits](https://github.com/MateoBodon/Corne-Case-Accesorie-Design/tree/0ddfc56a09430e4f1f01909f93e55fdde143a390)

I also worked on team forecasts for [wheat](https://github.com/MateoBodon/wheat_project/tree/f6a1a33cb740c10de517bfad93630532dfc162e1)
and [gasoline](https://mateobodon.com/work/gasoline-forecast).

### Offline guides and credits

Download the raw HTML for [hedging](https://github.com/MateoBodon/quant-pricer-cpp/blob/032cb979daad5b6b50f3c40934f22c8e1b48d12a/docs/images/zero-volatility.html),
[convergence](https://github.com/MateoBodon/MateoBodon/blob/6fe14b47764be526c64448425158a2f5d2e6413f/guides/convergence.html)
or [risk](https://github.com/MateoBodon/MateoBodon/blob/6fe14b47764be526c64448425158a2f5d2e6413f/guides/risk.html)
and open the file in a browser. The [grid checker](https://github.com/MateoBodon/MateoBodon/blob/6fe14b47764be526c64448425158a2f5d2e6413f/guides/verify_grid.py)
compares the offline guide with the two source tables.

OpenAI Codex implemented the recent pricing and learning corrections,
the backtest replay and statistical checks, the additional economics
and geometry checks, and the interactive guides. The project notes
distinguish these additions from the original work.

## Working toolkit

`C++20` · `Python` · `SQL` · `kdb+/q` · `CMake` · `OpenMP` · `NumPy/pandas` ·
`PyTorch` · `CVXPY` · `WRDS/CRSP` · `GitHub Actions`

## Contact

[mateo.bodon@yale.edu](mailto:mateo.bodon@yale.edu)
