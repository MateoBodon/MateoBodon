# When the weights in a price rule settle down

In one setting of the [price model](https://github.com/MateoBodon/learning-from-prices-reproduction/blob/f51004192a6d748e57d78349b86ab7bca481f5bf/docs/PARTIAL_ORBIT.md), half the traders see a common signal. With each round of reasoning, the weights in the price rule approach fixed values. At update 70 the largest absolute error falls below 5% of the largest stationary weight. A program that stops here will miss 31 later violations of the limit.

The error falls along the even updates and along the odd updates. The odd ones take longer in this example. Update 131 is the last miss. **Every update from 132 onward meets the limit.**

![Relative coefficient error by update. The even updates first meet the 5% limit at 70. The odd updates first meet it at 133.](persistence.svg)

The distinction gives a practical stopping rule. For the corrected formula on a stable path from zero, **one odd update within the limit is enough**. If an even update meets the limit, check the next one before stopping. The argument applies to the four coefficients taken together. A particular price can have a smaller error because the effects of different coefficients can offset one another.

[Compare adjacent updates in the offline guide](convergence.html) · [Run the calculation](persistence.py)

## How often the first pass came early

The reproduction checks 8,100 combinations of the informed share and two variances. Of these, 6,267 are stable. Testing four error limits gives 25,068 comparisons. The original table stops at update 1,000. Extending the calculation answers two different questions.

- **The first pass came early in 139 comparisons.** In 82 of them it preceded the permanent start by just two updates. The gap of 62 above was the longest. The example uses prior variance 0.16, signal noise variance 0.01, supply shock variance 0.01 and risk aversion 2.
- **All 25,051 runs that lasted through update 1,000 continued indefinitely.** In the other 17 comparisons the first permanent start fell between 1,055 and 3,989.

Of the 139 comparisons with an early pass, 112 used the 5% limit and 27 used 1%. Only one first pass came after update 1,000. In the opening setting the error first reaches 1% at update 1,102 and stays within it from 1,114. The other two limits, 0.1% and 0.01%, had no reversals on this grid.

## A separate limit for each weight

The reproduction uses the same unit for every error, the size of the largest stationary weight. That makes it easy to overlook a large percentage error in a small weight.

At update 70 in the opening example, the weight on expected supply is **0.00189**. Its stationary value is **0.01881**. The weight is still about 90% too low even though the combined error has dipped below 5%.

From update 132 onward the combined error stays within 5%. The supply weight is still 82% too low. Requiring each weight to come within 5% of its own stationary value moves the permanent start to **1,912**.

| Limit | Shared | Own |
| ---: | ---: | ---: |
| 5% | 132 | 1,912 |
| 1% | 1,114 | 2,916 |
| 0.1% | 2,548 | 4,357 |
| 0.01% | 3,989 | 5,797 |

The shared limit uses the largest stationary weight. The last column uses each weight’s own magnitude. Both columns give permanent starts for the same path. Across the grid the separate limits delay the start in **23,223 of 25,068 comparisons**. The choice depends on what the calculation needs to preserve. To compare a small coefficient across models, its own scale may matter. To estimate a price, the size of the variable it multiplies matters too.

## An example beyond the grid

Even on the common scale, a test that ends at update 1,000 can give a misleading answer away from the grid. Take an informed share of 40%, risk aversion 2 and variances 0.2375, 0.01 and 2.00024, in the same order as above. Use the 5% limit again.

| Update | Error | At 5% |
| ---: | ---: | :--- |
| 1 | 5.26282% | Miss |
| 2 | 4.76145% | Pass |
| 999 | 5.04648% | Miss |
| 1,000 | 4.58366% | Pass |
| 1,001 | 5.04605% | Miss |
| 1,219 | 5.00005% | Miss |
| 1,220 | 4.54532% | Pass |
| 1,221 | 4.99963% | Pass |

Every even update passes. Every odd update through 1,219 fails. The first hit is **2**. The only start that works through 1,000 is **1,000** itself, a run of length one. The earliest start that works forever is **1,220**.

## Why an odd pass is enough

Write the four weights as $(1-s,s,q,zs)$. Stars denote stationary values. For each weight, take the absolute difference from its stationary value. Divide the largest of these differences by the largest absolute stationary weight.

Let $a,b,c$ be positive variances, $0<h\le 1$ the informed share and $A>0$ risk aversion. The [recurrences](https://github.com/MateoBodon/learning-from-prices-reproduction/blob/f51004192a6d748e57d78349b86ab7bca481f5bf/docs/PARTIAL_ORBIT.md#derivation) use

```math
z=-\frac{Ab}{h},\qquad
e=\frac{h(1-h)}{h^2+A^2bc}.
```

On a stable path $0 \le e < 1$. The reciprocal of the provisional signal weight is $r_0=1+b/(ah)$. The stationary signal and supply weights are

```math
s^{\ast}=\frac{1+e}{r_0+e},\qquad
q^{\ast}=\frac{-ez}{r_0+e}.
```

Set $\delta=e(1-s^{\ast})$ and $x=(-e)^k$. The first returned vector has $k=1$. The provisional weights used to start the iteration do not count as an output.

```math
s_k=\frac{s^{\ast}}{1+\delta x},\qquad
q_k=\frac{q^{\ast}(1-x)}{1+\delta x}.
```

The absolute errors in all four coordinates have the same factor. Its coefficient is $\delta s^{\ast}$ for each of the first two weights, $(1+\delta)|q^{\ast}|$ for the third and $\delta s^{\ast}|z|$ for the fourth. Let $C$ be the largest of these coefficients divided by the largest absolute stationary weight. The relative error is

```math
E_k=\frac{C e^k}{1+\delta(-e)^k}.
```

For either sign, $y/(1\pm\delta y)$ increases with $y$ between zero and one. Its denominator stays positive because $0\le\delta<1$. Along each parity, $e^k$ decreases or stays at zero. An odd update also has at least as much error as the next even one. The next numerator is smaller or equal and its denominator is larger or equal. This proves the stopping rule.

Let $o$ and $v$ be the first passing odd and even updates. The first hit is the smaller of the two. **The permanent start is one less than the larger.** The earlier parity already passes there. The later parity passes on the next update. Going back one more step would include the later parity’s last miss, unless the run already starts at 1.

### The effect of changing the scale

For $e>0$, divide each absolute error by the magnitude of its own stationary weight. In the same order as the four weights above, the coefficients of the common factor become

```math
e s^{\ast},\quad \delta,\quad 1+\delta,\quad \delta.
```

The first expression follows from $\delta=e(1-s^{\ast})$. The third is always largest, so the weight on expected supply alone determines the stricter test. Use $C=1+\delta$ in the same stopping rule. If $e=0$, the first output is already stationary. The zero weight then meets its zero error allowance exactly.

The difference in scale has a lower bound. For $0<e<1$ the supply weight has magnitude $e/(1+e)$ times that of the shock weight. The other three contributions to $C$ are at most $\delta$, and $\delta<e$. Hence

```math
C\le (1+\delta)\frac{e}{1+e}.
```

At every positive update the largest individual percentage error is therefore **more than twice** the error on the common scale. Both can still cross a given threshold on the same update.

## An arbitrarily long wait

Keep $h=2/5$, $A=2$, $a=19/80$ and $b=1/100$. Vary only the supply shock variance, setting $c=2+6/n$ for a positive integer $n$. The example above uses $n=25{,}000$. Substitution gives

```math
e=\frac{n}{n+1},\qquad
\delta=\frac{2n}{40n+21}.
```

The signal weight is the largest stationary weight in absolute value. The supply error is $21/40$ of the signal error and the shock error is $1/20$ as large. Thus $C=\delta$. Put $W_k=\delta e^k$. The two tests at 5% reduce to

```math
\begin{aligned}
\text{even } k &:\quad W_k\le 1/19,\\
\text{odd } k &:\quad W_k\le 1/21.
\end{aligned}
```

Every even update passes because $W_k<1/20$. For any fixed odd update, $W_k$ tends to $1/20$ as $n$ increases. That exceeds $1/21$. Pick an odd update as far out as you like and take $n$ large enough that it still fails. The first hit is then 2 and the permanent start is later than the update you chose. Each individual path remains stable.

## Reproduce the comparison

Download [persistence.py](persistence.py). Python 3.10 or later suffices. The script works offline. It searches each parity separately and uses integer comparisons before it rounds the displayed errors.

```sh
python3 \
  persistence.py \
  --csv starts.csv \
  --figure plot.svg
```

The CSV includes a separate sweep with fixed variances. Its 244 comparisons are outside the grid totals above. A blank in `through_1000` means the final update failed. The `first` and `permanent` columns use the common scale without a cutoff. The `per_weight` column gives the permanent start under separate limits.

To check the first hit and the start through 1,000 by direct iteration, use [this revision of the reproduction](https://github.com/MateoBodon/learning-from-prices-reproduction/tree/f51004192a6d748e57d78349b86ab7bca481f5bf) with Python 3.12. Save `persistence.py` in the repository root. Run its [direct iteration script](https://github.com/MateoBodon/learning-from-prices-reproduction/blob/f51004192a6d748e57d78349b86ab7bca481f5bf/replication/compare_starts.py) from there with the argument `--csv control.csv`. Then check both answers for every stable case.

```sh
python3 \
  persistence.py \
  --check control.csv
```

[Francesca Bastianello and Paul Fontanier](https://github.com/MateoBodon/learning-from-prices-reproduction/blob/f51004192a6d748e57d78349b86ab7bca481f5bf/PROVENANCE.md) developed the model. Mateo Bodon wrote the [original preprint](https://doi.org/10.21203/rs.3.rs-10743822/v1). Codex derived the stopping rule and counterexample for this follow-up and wrote the note, figure and calculation.
