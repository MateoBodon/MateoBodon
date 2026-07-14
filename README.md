# Mateo Bodon

### Quant research · numerical methods · research engineering

I'm an Applied Mathematics, Computer Science & Economics student at Yale. I
build systems that turn market questions into reproducible evidence—from modern
C++ pricing engines and leakage-aware backtests to commodity and
prediction-market research packages.

My current interests include volatility surfaces, market microstructure, robust
portfolio risk, point-in-time data, and the engineering that makes quantitative
results auditable.

## Evidence snapshot

| Project | Current completed evidence | Boundary |
| --- | --- | --- |
| **[quant-pricer-cpp](https://github.com/MateoBodon/quant-pricer-cpp)** | `0.862¢` max parity difference on vanilla/barrier/American samples; `14.2×` lower Heston-grid input materialization at the frozen test shape | Dated validation artifacts; source/GitHub release, not PyPI |
| **[microalpha](https://github.com/MateoBodon/microalpha)** | Six frozen mechanisms evaluated on 2017–2022 validation; every candidate failed at least one preregistered gate | Latest completed economic ledger as of 2026-07-11; 2023–2025 holdout remains sealed |

## Selected work

| Project | What it demonstrates |
| --- | --- |
| **[quant-pricer-cpp](https://github.com/MateoBodon/quant-pricer-cpp)** | C++20/Python option-pricing library spanning analytic, Monte Carlo/QMC, PDE, Heston, exotics, Greeks, and reproducible numerical validation |
| **[microalpha](https://github.com/MateoBodon/microalpha)** | Event-driven research engine with timestamp guards, `t+1` execution, walk-forward validation, transaction costs, and artifact-bound claims |
| **[Wheat Tightness](https://github.com/MateoBodon/wheat_project)** | Official-source commodity research system with an explainable scorecard, scenarios, deck, provenance, and frozen as-of conclusions |
| **[Magnetic Corne Cases](https://github.com/MateoBodon/Corne-Case-Accesorie-Design)** | Original 3D-printable keyboard, travel-case, and wrist-rest system used by the split-keyboard community |

## How I work

- **Chronology before performance** — point-in-time inputs, explicit clocks, and
  no silent lookahead.
- **Costs and uncertainty are first-class** — turnover, slippage, borrow,
  confidence intervals, baselines, and stress tests belong beside the result.
- **Independent checks beat confident prose** — cross-engine parity,
  walk-forward evaluation, falsification tests, and reproducible artifacts.
- **Negative results stay visible** — a failed preregistered gate is evidence,
  not a reason to move the goalposts.

## Working toolkit

`C++20` · `Python` · `SQL` · `kdb+/q` · `CMake` · `OpenMP` · `NumPy/pandas` ·
`PyTorch` · `CVXPY` · `WRDS/CRSP` · `GitHub Actions`

## Contact

[mateo.bodon@yale.edu](mailto:mateo.bodon@yale.edu)
