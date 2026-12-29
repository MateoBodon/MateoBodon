# Sharp bounds for fitting American puts with European prices

Keep the forward price of **156.25** and the discount factor of **0.64** from the [two-year tree](README.md). A European model that matches the puts struck at 100 and 125 needs a stock price ceiling of at least **800**. Add the put at 150 and exact agreement becomes impossible even without a ceiling.

The error on those three puts can still be arbitrarily small. Adding a fourth strike strictly between 125 and 150 sets a positive lower bound on the error. The bound is highest where exercising today and waiting are worth the same. If we [change the interest rate](#the-same-prices-at-zero-interest), a European model can fit every strike exactly.

Prices are in dollars per share. Let S be any nonnegative stock price at expiry with risk-neutral mean 156.25. Write D for the discount factor.

## The upper tail implied by two puts

Put–call parity would give calls worth 56 and 54. Their difference
costs 2 and pays 25 whenever S exceeds 125. It pays at least zero
everywhere else. So the probability p of finishing above 125 is at
most 2/(25D) = 1/8. The call worth 54 requires p to be positive.

```math
 E[S\mid S > 125]=125+\frac{54}{Dp}\ge 800.
```

Since the conditional mean cannot exceed the ceiling, the ceiling is at least 800. Equality requires p = 1/8 and all of that upper-tail mass at 800.

One fit keeps the first year and even the lower branch of the tree.
After a move to 50, leave the equally likely outcomes at 25 and 100.
After a move to 200, change the outcomes to 200/3 and 800 with
probabilities ¾ and ¼. The conditional mean is still 250.

Changing the **upper** branch reproduces the value of exercising on
the **lower** branch. The new expiry-only puts match the original
prices at every strike where waiting today is optimal.

## The exercise boundary

Let A(k) be the original put price at strike k. Work backward over
strikes from 0 to 150. After a move to 50, exercise first wins above
200/3, where k − 50 overtakes 0.4(k − 25). Above 100, waiting is
worth 0.8k − 50 and still loses. After a move to 200, waiting wins
or ties throughout the interval.

Discount the two branches. The value of waiting today is

```math
 \begin{aligned}
 W(k)&=0.16(k-25)^+\\
 &\quad+0.24(k-200/3)^+\\
 &\quad+0.16(k-100)^+.
 \end{aligned}
```

The superscript + takes the positive part. Dividing these three
coefficients by D gives the probabilities at 25, 200/3 and 100
in the modified tree. The remaining 1/8 at 800 contributes nothing
to these puts.

Take the larger of W(k) and k − 100. From 100 through 150, W(k)
is 0.56k − 36. Immediate exercise catches it at **r = 1600/11** and wins thereafter.

## The same prices at zero interest

Keep the American prices from the original tree. For the European model alone, set interest to zero. With the stock still at 100 and no dividends, the forward price is now 100 and the discount factor is 1.

| Stock at expiry | Probability |
|---:|---:|
| 25 | 4/25 |
| 200/3 | 6/25 |
| 100 | 4/25 |
| 1600/11 | 11/25 |

The probabilities sum to one. Their contributions to the mean are 4, 16, 16 and 64, which sum to 100. One model keeps the stock at 100 through the first year and draws its final price from this distribution.

Up to the exercise boundary r, the first three outcomes give exactly the three terms of W(k). The fourth pays nothing. Above r every outcome pays, so the European put is worth k − 100.

The American price also stays at k − 100 for every strike above r. A one-dollar increase in the strike can raise each option value a year from now by at most a dollar, whether the holder exercises then or waits until expiry. Discounting one year makes the increase in W at most 80 cents. Immediate exercise gains the full dollar. Once it catches up, it stays ahead.

The prices therefore agree at **every nonnegative strike**. At 100, 125, 145.45 and 150 they are 20, 34, 45.452 and 50. The [exact check](check.py) compares the European price with immediate exercise and the four possible ways of exercising after the first move. Between successive bends, each policy has a linear value and one policy matches the European price at both ends. The check also compares slopes beyond the last bend.

## Choosing a fourth strike

Return to the original forward price of 156.25 and discount factor D = 0.64. Keep strikes 100, 125 and 150 and add any k between 125 and 150.
Transform the targets to c(k) = A(k) + 100 − Dk. A fitted European
put transforms to a genuine call C(k) with the same pricing error.
The targets at 100, 125 and 150 are 56, 54 and 54. Between the
last two strikes they satisfy

```math
 c(k)=\max(64-0.08k,\ 0.36k).
```

Suppose every absolute error is at most e. We need only consider
e below 54, so the call at 150 stays positive. A lower strike must
cost strictly more. At an interior k that requires c(k) + e > 54 − e.
At the endpoints, the original equal targets already rule out zero
error. The sharp lower limit in dollars is half the gap,
L(k) = (54 − c(k))/2. In terms of the strike,

```math
 L(k)=\begin{cases}
 0.04(k-125)&k\le r,\\
 0.18(150-k)&k\ge r.
 \end{cases}
```

The constructions below approach this limit. No distribution attains
it. The two lines meet at r, with L(r) = 9/11. The nearest cent
strikes give 81.80 cents at 145.45 and 81.72 cents at 145.46.

## A finite ceiling on the stock price

Suppose S cannot exceed U, with U at least 400. A call struck at
150 pays at most a fraction of what a call struck at j pays.
Write this fraction as λⱼ = (U − 150)/(U − j). For each tested j below 150,

```math
 \begin{aligned}
 54-e &\le C(150)\\
      &\le \lambda_j C(j) \le \lambda_j(c(j)+e).
 \end{aligned}
```

Solve for e and take the largest of these lower bounds.

```math
 e_U=\max_j\frac{54-\lambda_j c(j)}{1+\lambda_j}.
```

For the original prices compare j = 100 and 125. With r added,
100 and r suffice. In both cases 100 sets the bound up to
U = 812.50, where the error is one dollar.

| Ceiling U | Three strikes | Add r |
|:---|---:|---:|
| 400 to 812.50 | (1500 − U)/(U − 125) | Same |
| Above 812.50 | 1350/(2U − 275) | 9U/(11U − 1625) |

At 400 both tests give 4. At 67,637.50 the three-strike error falls
to one cent. For any fourth strike, letting U grow sends the maximum
of the bounds to L(k).

A fourth strike can be redundant even above 812.50. At a ceiling of
1,000, adding 149 leaves the error at 18/23. Adding r raises it
to 24/25. Comparing the bound at k with the one at 125 shows that
a fourth strike between 125 and 150 helps for U above 812.50 exactly when

```math
 125 < k < 150-\frac{3750}{U+12.5}.
```

## Constructing a distribution that attains the bound

Pick a maximizing j and set e equal to the bound. A European put price is a convex function of its strike. At a possible terminal price, the slope jumps by the discount factor times the probability of that price. We use those jumps to construct the distribution.

1. Put mass 1/4 + 3e/80 at 25 and 3/8 − 3e/80 at 200/3. The put
   error rises from zero at 25 to +e at 200/3 and stays there through
   100. Both masses are nonnegative. Indeed e is at most 4,
   since the fraction increases with U and strike 100 dominates at 400. The put slope just below 100 is 0.4.
2. From 100 through j, join the tested prices A(k) + e by straight
   lines. Convexity makes the slopes nondecreasing. When j exceeds
   100 the first slope is 0.56.
3. At j, switch to the straight **call** line through (150, 54 − e)
   and (U, 0). It passes through (j, c(j) + e). By the choice of j,
   its extension lies at or below every other tested upper price
   limit. The incoming call slope therefore cannot exceed the line’s
   slope. If j = 100, the incoming slope is −0.24 and the new one
   is −55/(U − 125), at least −0.20. Convexity of c keeps the line
   above the lower limits between j and 150.
4. Beyond U set the call to zero. Converting back to puts gives a
   continuous curve with slopes increasing from zero to D. Divide
   each slope increase by D to recover a probability. The final line
   Dk − 100 ensures the mean is 100/D = 156.25.

When r is included, this fit works on the **entire interval**.
Through 100 the error stays between zero and e. From 100 to 150
the only interior bend of A is r. Every bend of the fitted put
there is also tested. Between bends the error is linear.

The [exact implementation](check.py) constructs these distributions,
checks their means and pricing errors and works backward through
the original tree.

## An independent check

There is also a way to solve the fit using puts alone. Split each
possible stock price between the nearest tested strikes on either
side, including 0 and U as endpoints. Preserve its mean when
splitting. The tested payoffs are linear on that interval, so their
prices stay the same.

It suffices to put probability on those few points. Minimize the
common error allowance subject to total mass one, the fixed mean
and the two price inequalities at each strike. For the entire
interval include all bends of A. Neither curve can then have an
untested bend before 150.

[The independent solver](independent.py) enumerates the exercise
policies and solves this linear program with fractions. It checks
both a feasible distribution and an equal lower bound from the
dual problem. It also tests either side of the two points where
the binding constraint changes.

## Related results

[Davis and Hobson](https://warwick.ac.uk/fac/sci/statistics/staff/academic-research/hobson/publications/range.pdf)
study consistency of finitely many option prices.
[Gerhold and Gülüm](https://arxiv.org/abs/1608.05585) allow price
intervals. [Cox and Hoeggerl](https://arxiv.org/abs/1301.5467)
consider American puts alongside European prices at the same maturity.
Here the objective is to minimize the worst error of a European fit to the exercise values in one two-year tree.
