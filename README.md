# Mateo Bodon

### Quant research · numerical methods · research engineering

I'm an Applied Mathematics, Computer Science & Economics student at Yale. I
build systems that turn market questions into reproducible evidence—from modern
C++ pricing engines and leakage-aware backtests to commodity and
prediction-market research packages.

My current interests include volatility surfaces, market microstructure, robust
portfolio risk, point-in-time data, and the engineering that makes quantitative
results auditable.

## Selected work

The interactive examples run offline. On each HTML page, choose **Download raw
file**, then open the saved file in a browser.

### [C++ option pricing and portfolio risk](https://github.com/MateoBodon/quant-pricer-cpp/tree/f47ff9278290f8f91ec7ecaf5e769569a53c9a84)

The underlying can trade below a European call’s strike today while the call is
certain to pay off in a zero-volatility model. The library priced one such call correctly but
gave it a delta of zero. The repair reduced mismatches from **248 to 0**
on 448 targeted cases away from the exercise boundary.

<img src="https://raw.githubusercontent.com/MateoBodon/quant-pricer-cpp/f47ff9278290f8f91ec7ecaf5e769569a53c9a84/docs/images/forward-boundary.svg" alt="A zero-volatility call with strike 100 starts gaining value at spot 96.08. At spot 98 its slope is 0.99005." width="544">

[Explore the 480 cases](https://github.com/MateoBodon/quant-pricer-cpp/blob/f47ff9278290f8f91ec7ecaf5e769569a53c9a84/docs/images/zero-volatility.html) · [Check the calculation](https://github.com/MateoBodon/quant-pricer-cpp/blob/fd52fa42d2c198630743f16e3406598610ee8f29/docs/agent_runs/20261227_040042_ticket-100_deterministic-greeks/RESULTS.md) · [Historical v0.4.0 benchmark](https://github.com/MateoBodon/quant-pricer-cpp/releases/tag/v0.4.0)

The earlier Apple M3 Pro benchmark processed **20.25 million positions/s**
on a book of 100,000 calls and **32.13 million scenario cells/s** in a
separate stress test. The correctness repair is on the source branch.

### [Microalpha · how to check a backtest](https://github.com/MateoBodon/microalpha/tree/6c1e66a930d97962910aaad5caa0582702ef3d9e)

A report can charge the wrong commission and still pass a checksum test.
The replay catches all **16** deliberately altered ledgers after their
hashes are recomputed.

In 2,198 historical sessions, volatility targeting reduced the worst drawdown
from 34.22% to 15.31% and earned less than the market. Excess Sharpe was
0.83 against 0.71. The paired interval includes zero. The separate four-lookback test of mean
differential return against the fixed allocation gave `p=0.4665`. This sample does not establish alpha.

[Change the benchmark](guides/risk.html) · [Inspect the comparisons](https://github.com/MateoBodon/microalpha/blob/6c1e66a930d97962910aaad5caa0582702ef3d9e/docs/market-case.md) · [Original v0.3.0 release](https://github.com/MateoBodon/microalpha/releases/tag/v0.3.0)

### Computational economics

- [Learning from Prices](https://github.com/MateoBodon/learning-from-prices-reproduction/blob/9cc1f676775f146569219a4ef8f382282cefc03a/docs/PARTIAL_ORBIT.md) · Correcting the first update changes 13,125 of 32,400 reported convergence entries. All 8,100 stability classifications survive. [Download the interactive comparison](https://github.com/MateoBodon/MateoBodon/blob/main/guides/convergence.html) using **Download raw file**, then open it in your browser. [Check both tables](https://github.com/MateoBodon/MateoBodon/blob/main/guides/verify_grid.py).
- [Auction fees](https://github.com/MateoBodon/auction-fee-financing-reproduction/tree/1aa2b113cbddc4df5c4505113c4ffbaa06cfcb58) · Why two very different fees can give the same chance of a successful auction.
- [Collateral and Treasury scarcity](https://github.com/MateoBodon/collateral-eligibility-reproduction/tree/32bb704c02234e21324c456a6f184fed2436303b) · Three examples in which fixing investor quantities reverses the result.

### Forecasting and hardware

- [Wheat Tightness](https://github.com/MateoBodon/wheat_project) · A dated commodity scorecard with official data, scenarios and the evidence available at the forecast date.
- [Magnetic Corne cases](https://github.com/MateoBodon/Corne-Case-Accesorie-Design/tree/0ddfc56a09430e4f1f01909f93e55fdde143a390) · A split keyboard, cover and wrist rest. The numbered guide shows which magnet positions the two accessories share. The checker tests the exported geometry.

OpenAI Codex contributed the new pricing fix, market replay, numerical
corrections, supplemental checks and illustrated guides. Each project
describes its sources, contributors and limits.

## How I work

- **Chronology before performance** — point-in-time inputs, explicit clocks, and
  no silent lookahead.
- **Costs and uncertainty are first-class** — turnover, slippage, borrow,
  confidence intervals, baselines, and stress tests belong beside the result.
- **Independent checks beat confident prose** — cross-engine parity,
  walk-forward evaluation, falsification tests, and reproducible artifacts.
- **Claims match the evidence** — descriptive risk reduction, synthetic
  correctness controls, and investable alpha are kept explicitly distinct.

## Working toolkit

`C++20` · `Python` · `SQL` · `kdb+/q` · `CMake` · `OpenMP` · `NumPy/pandas` ·
`PyTorch` · `CVXPY` · `WRDS/CRSP` · `GitHub Actions`

## Contact

[mateo.bodon@yale.edu](mailto:mateo.bodon@yale.edu)
