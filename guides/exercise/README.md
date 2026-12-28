# Which put reveals early exercise?

An expiry-only model can come within a cent of three put prices
that include early exercise. To do it, the model must let a stock
that starts at 100 reach **67,637.50**, even though the original
tree stops at 400.

Add a fourth put at **145.45** and every expiry-only fit misses at
least one price by **more than 81.8 cents**, however high the stock
can go.

In this two-year tree, a stock starts at 100, pays no dividends and
halves or doubles each year. A dollar grows to 1.25 over a year.
Each branch has
risk-neutral probability ½, so its present value weight is 0.4.
The holder can sell at the strike today, in a year or at expiry.

| Strike | Put value | Best choice today |
|---:|---:|:---|
| 100 | 20 | Wait |
| 125 | 34 | Wait |
| 150 | 50 | Exercise |

At a strike of 125, the holder would exercise for 75 if the stock fell
to 50 after a year. At 200, waiting would be worth 10. Those two
choices are worth 0.4 × (75 + 10) = **34** today. The
[two-step calculation](https://mateobodon.com/work/quant-pricer#exercise)
lets you take away that middle date.

## What an expiry-only fit would imply

Keep the same forward of 156.25 and discount factor of 0.64. Let the
model choose **any** nonnegative stock price distribution at expiry.
Ask how small it can make the largest absolute error across the puts.

For a European put, add 100 and subtract 0.64 times the strike to
obtain the corresponding call price. Applying that rule to the table
gives **56, 54 and 54**. These are the call prices the fit would need.

A call struck at 125 pays more than one struck at 150 whenever the
second call pays anything. The two calls cannot both be worth 54.
With a ceiling of 67,637.50 the model can price the puts at
20.01, 34.01 and 49.99. The [construction](BOUNDS.md) shows why
shrinking the error further requires an even higher ceiling.

## Where to look next

![With the three original strikes fixed, the lower bound rises from zero at 125 to about 81.8 cents near 145.45, then falls to zero at 150.](strike.svg)

At a strike of 145.45, waiting is worth 45.452. Exercising now pays
45.45. Waiting wins by just a fifth of a cent.

The call implied by treating that put as European would cost 52.364.
The call at 150 would still cost 54. To undo that reversal, the model
could raise the first price and lower the second. Splitting the
1.636 gap equally leaves the calls tied at a positive value, which
also fails. At least one error must exceed half the gap.

The exact turning point is 1600/11. Exercise and waiting tie there.
Adding that strike alone gives the same worst-case test as checking
**every strike from 0 to 150**, even with a fixed stock ceiling of
400 or more. At 400, the highest price in the tree, the three
original puts already force a four-dollar error. The extra strike
matters when the fitted model has more room in its upper tail.

[Prove the bounds](BOUNDS.md) · [Inspect the exact calculations](check.py)

## Reproduce the comparison

Run these in this directory with Python 3.11 or later. They need only
the standard library.

```sh
python3 check.py
python3 figure.py > comparison.svg
python3 independent.py
```

The last command solves the same pricing problems by linear
programming. It checks the best fit directly from the put payoffs,
without the call transformation. See [why this works](BOUNDS.md#an-independent-check).

To compare against [Quant Pricer at 1174799](https://github.com/MateoBodon/quant-pricer-cpp/tree/11747992a06d6e7758dfb7e93f6aa4e6f064eaca),
follow its README, substituting the revision linked here at the
checkout step. Run `python3 check.py --library`. The check calls
`american_binomial` with two steps, annual volatility ln(2) and
continuously compounded interest ln(1.25). It tests the tree prices.
The bounds follow separately from the payoffs.

Mateo Bodon maintains Quant Pricer. Codex derived and checked this
example using the library’s two-step tree. The example uses
model prices throughout.
