# Detecting early exercise in put prices

Three put prices can nearly hide the value of exercising early. In the two-year model below, a European put model can match all three within a cent, but only if it allows the stock to reach **67,637.50**. The original tree starts at 100 and ends no higher than 400.

A fourth strike changes the test. Add the put at **145.45** and every European fit misses at least one of the four prices by **more than 81.8 cents**, however high the stock can go.

## The exercise decision

All prices are in dollars per share. A stock pays no dividends and halves or doubles each year with equal risk-neutral probabilities. A dollar grows to 1.25 in a year, so each branch carries a present value weight of ½ ÷ 1.25 = 0.4. The holder can sell the stock at the strike today, in one year or at expiry.

| Strike | Put value | Best choice today |
|---:|---:|:---|
| 100 | 20 | Wait |
| 125 | 34 | Wait |
| 150 | 50 | Exercise |

At a strike of 125, a fall to 50 after one year makes immediate exercise worth 75. A rise to 200 makes waiting worth 10. Today those two choices are worth 0.4 × (75 + 10) = **34**, more than the 25 available from exercising now. [Remove the middle exercise date](https://mateobodon.com/work/quant-pricer#exercise) to see how that changes the price.

## Fitting the same prices at expiry

Give the European model every advantage. It can choose any distribution of nonnegative stock prices at expiry as long as it keeps the forward price of 156.25 and the discount factor of 0.64. Its objective is to minimize the largest absolute error across the puts.

Put–call parity converts a European put price into a call price by adding 100 and subtracting 0.64 times the strike. The three target prices would imply calls worth **56, 54 and 54**.

The last two calls cannot have the same positive value. Whenever the call at 150 pays anything, the call at 125 pays 25 more. A model can make that event extremely rare and still deliver the required call value by allowing an extreme stock price. With a ceiling of 67,637.50 it can fit the puts at 20.01, 34.01 and 49.99. The [exact construction](BOUNDS.md) shows why a tighter fit requires an even higher ceiling.

## The fourth strike

![For a fourth strike between 125 and 150, the lower bound on the largest error rises from zero to just over 81.8 cents at the exercise boundary, then falls to zero.](strike.svg)

At 145.45, waiting is worth 45.452. Exercising now pays 45.45. The difference is just a fifth of a cent, but the implied European call would be worth 52.364. That is 1.636 less than the call at the higher strike of 150.

To undo the reversal, a model could raise the first price and lower the second. Splitting the gap evenly leaves two calls tied at a positive price, which still fails. At least one error must exceed half the gap.

The exact exercise boundary is **1600/11**, where waiting and exercising tie. Adding that one strike to the original three gives the same worst-case test as checking every strike from 0 to 150. This holds for any stock price ceiling of 400 or more. At 400, the three original puts already force a four-dollar error. The extra strike matters once the ceiling exceeds 812.50.

[Derivation and proof](BOUNDS.md) · [Exact calculations](check.py)

## Reproduce the comparison

From this directory, use Python 3.11 or later and the standard library.

```sh
python3 check.py
python3 figure.py > comparison.svg
python3 independent.py
```

The first command prices the tree and checks the fitted distributions. The second draws the figure. The [independent solver](independent.py) works directly from the put payoffs and checks the bounds by [linear programming](BOUNDS.md#an-independent-check).

To check the tree against [Quant Pricer](https://github.com/MateoBodon/quant-pricer-cpp/tree/11747992a06d6e7758dfb7e93f6aa4e6f064eaca), follow the library’s build instructions at the linked revision, then return here in the same Python environment. Run `python3 check.py --library`. The check calls `american_binomial` with two steps, annual volatility ln(2) and continuously compounded interest ln(1.25). The bounds follow separately from the payoffs.

Mateo Bodon maintains Quant Pricer. Codex derived and checked this mathematical example using the library’s two-step tree.
