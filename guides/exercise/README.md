# Detecting early exercise in put prices

Hold the forward price at **156.25** and the discount factor at **0.64**. A European model can then match three American put prices from this two-year tree to within a cent each. Add the put struck at **145.45** and at least one of the four prices must be off by **more than 81.8 cents**.

If we let the European model use zero interest, [four possible stock prices](BOUNDS.md#the-same-prices-at-zero-interest) suffice to match the American puts at every nonnegative strike.

## The exercise decision

All prices are in dollars per share. The stock starts at 100, pays no dividends and halves or doubles each year with equal risk-neutral probabilities. A dollar grows to 1.25 in a year, so each branch carries a present value weight of ½ ÷ 1.25 = 0.4. The holder can sell the stock at the strike today, in one year or at expiry.

| Strike | Put value | Best choice today |
|---:|---:|:---|
| 100 | 20 | Wait |
| 125 | 34 | Wait |
| 150 | 50 | Exercise |

At a strike of 125, a fall to 50 after one year makes immediate exercise worth 75. A rise to 200 makes waiting worth 10. Today those two choices are worth 0.4 × (75 + 10) = **34**, more than the 25 available from exercising now. [Remove the middle exercise date](https://mateobodon.com/work/quant-pricer#exercise) to see how that changes the price.

## Fitting the same prices at expiry

A European put allows exercise only at expiry. Over two years a dollar grows to 1.5625, so the forward price is 156.25 and the discount factor is 1 ÷ 1.5625 = 0.64. Allow any distribution of nonnegative stock prices with that forward price as its mean. The aim is to minimize the largest absolute error across the puts.

Put–call parity converts a European put price into a call price by adding 100 and subtracting 0.64 times the strike. The three target prices would imply calls worth **56, 54 and 54**.

The last two calls cannot have the same positive value. Whenever the call at 150 pays anything, the call at 125 pays 25 more. A model can make that event extremely rare and still deliver the required call value by allowing an extreme stock price.

The original tree tops out at 400. To come within a cent on all three puts, the European model needs a ceiling of at least **67,637.50**. At that ceiling it can price them at 20.01, 34.01 and 49.99. The [exact construction](BOUNDS.md) shows why a tighter fit requires an even higher ceiling.

## The fourth strike

[![With the forward at 156.25 and discount factor at 0.64, the lower bound on the largest error rises from zero at a strike of 125 to just over 81.8 cents at the exercise boundary, then falls to zero at 150.](strike.svg)](https://mateobodon.com/work/put-strikes)

At 145.45, waiting is worth 45.452. Exercising now pays 45.45. The difference is just a fifth of a cent, but the implied European call would be worth 52.364. That is 1.636 less than the call at the higher strike of 150.

To undo the reversal, a model could raise the first price and lower the second. Splitting the gap evenly leaves two calls tied at a positive price, which still fails. At least one error must exceed half the gap.

The exact exercise boundary is **1600/11**, where waiting and exercising tie. Adding that one strike to the original three gives the same worst-case test as checking every strike from 0 to 150. This holds for any stock price ceiling of 400 or more. At 400, the three original puts already force a four-dollar error. The extra strike matters once the ceiling exceeds 812.50.

[Move the fourth strike](https://mateobodon.com/work/put-strikes) · [Derivation and proof](BOUNDS.md) · [Exact calculations](check.py)

## Reproduce the comparison

From this directory, use Python 3.11 or later and the standard library.

```sh
python3 check.py
python3 figure.py > fit.svg
python3 independent.py
```

The first command prices the tree, checks the fitted distributions and verifies the zero-interest example at every strike. The second draws the figure. The [independent solver](independent.py) works directly from the put payoffs and checks the bounds by [linear programming](BOUNDS.md#an-independent-check).

To check the tree against [Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp/tree/11747992a06d6e7758dfb7e93f6aa4e6f064eaca), follow the library’s build instructions at the linked revision, then return here in the same Python environment. Run `python3 check.py --library`. The check calls `american_binomial` with two steps, annual volatility ln(2) and continuously compounded interest ln(1.25). The bounds follow separately from the payoffs.

Mateo Bodon maintains Quant Pricer. Codex derived and checked the bounds and the zero-interest example for the library’s two-step tree.
