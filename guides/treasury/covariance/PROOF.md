# Covariance repair under a condition number constraint

In the [ten-year Treasury example](README.md), a new variance forces a choice about the cross-covariances. Rescaling them to preserve correlations moves the vector by 33.0252 bp². Holding the smallest and largest eigenvalues to the resulting bounds leaves little room for improvement. The best distance is 33.0044 bp². Capping their ratio alone brings it down to **29.1100 bp²**.

The difference comes from allowing both ends of the spectrum to move. A lower bound alone tends to push the largest eigenvalue up. Under a ratio cap the smallest eigenvalue can rise too, so the matrix can absorb that change without worse conditioning. The proof below gives the precise conditions and shows how to certify the numerical minimum.

## The minimum feasible variance

Put the chosen maturity first. Its original variance is $`a`$, its
proposed variance is $`t > 0`$, and the other maturities keep their block
$`C`$. The only entries we can move are the covariances $`b`$ between
the chosen maturity and the rest.

```math
\begin{aligned}
 B &=\begin{pmatrix}a&b^T\\b&C\end{pmatrix}\succ0,\\
 M(x) &=\begin{pmatrix}t&x^T\\x&C\end{pmatrix}.
\end{aligned}
```

For weights $`(1,z)`$, let $`v=z+C^{-1}x`$. The variance under $`M(x)`$ is

```math
t-x^TC^{-1}x+v^TCv.
```

Weights with zero first entry give a nonnegative variance because $`C`$ is positive definite. Rescale any other vector so its first entry is one. The quadratic term vanishes at $`z=-C^{-1}x`$, so $`M(x)`$ is positive semidefinite exactly when $`t\ge x^TC^{-1}x`$. At equality it is singular.

With $`x=b`$ the threshold is the variance of the part of the first
series explained by its linear regression on all the others. It also
equals $`a-1/(B^{-1})_{11}`$ by block inversion. The same rule works on
any principal submatrix containing the chosen maturity. The most
demanding pair requires $`\max_j b_j^2/C_{jj}`$, which may be much less.

The [original adjustment](https://github.com/MateoBodon/fjs-dealias-portfolio/blob/f73d8acecfcdd19917d0d0d9e25911cfcf02b54d/src/fjs/overlay.py#L429-L475)
can also act along a unit vector. Choose an orthonormal basis starting
with that vector. A single update gives $`M(b)`$ in those coordinates.
If the direction was already an eigenvector of $`B`$, then $`b=0`$ and
every positive target fits.

Otherwise, when the target falls short, adding
$`-\lambda_{\min}(M(b))`$ to every diagonal entry is the smallest
uniform shift that works. For a negative computed minimum the code
adds another $`10^{-8}`$ in input units on the normal eigensolver path.
A shift of $`r`$ raises the variance of any holding $`w`$ perpendicular to
the update by $`r\Vert w\Vert ^2`$. The first step alone left that variance intact.

## Correlation-preserving rescaling

Consider a cut, $`0 < t < a`$. Put $`d=\sqrt{t/a}`$. Multiplying the chosen
series by $`d`$ gives $`x=db`$ and preserves positive definiteness by
congruence. Call the extreme eigenvalues of $`M(db)`$ $`h`$ and $`H`$.
Assume for now that

```math
h < \lambda_{\min}(C)\le\lambda_{\max}(C) < H.
```

Write $`P=(C-hI)^{-1}`$ and $`Q=(HI-C)^{-1}`$. Completing the square at
each end gives two ellipsoids.

```math
\begin{aligned}
M(x)\succeq hI &\iff x^TPx\le t-h,\\
M(x)\preceq HI &\iff x^TQx\le H-t.
\end{aligned}
```

Both inequalities bind at $`db`$ since the corresponding shifted
matrices are singular. A larger multiple of $`b`$ violates **both**.
So preserving the correlations is already the nearest choice along
that line even if only the condition number $`H/h`$ matters.
To move less, the covariances must change in different proportions.

Minimize $`\tfrac12\Vert x-b\Vert ^2`$. Counting both copies of $`x`$ in the full
matrix changes the scale of this objective but leaves the answer
unchanged. Each feasible set is convex, contains zero in its interior
and has a unique projection. With just the requirement $`M(x)\succeq0`$,
the nearest repair of an invalid request lies on the singular boundary.

## The effect of a lower eigenvalue bound

Let $`c_i`$ run over the distinct eigenvalues of $`C`$ on whose eigenspaces
$`b`$ has a nonzero projection $`b_i`$. Write $`k`$ for their count. In this
basis set

```math
p_i=\frac{1}{c_i-h},\qquad s_i=\frac{1}{H-c_i}.
```

With only the lower bound, stationarity gives $`y_i=f_i b_i`$ with
$`f_i=1/(1+\alpha p_i)`$. All other components vanish. The lower bound
is tight because $`b`$ violates it. Its multiplier $`\alpha > 0`$ solves

```math
\sum_i \Vert b_i\Vert ^2p_i(f_i^2-d^2)=0.
```

The left side decreases strictly through zero. Normalize
$`\Vert b_i\Vert ^2p_i`$ to weights $`w_i`$. Their weighted mean of $`f_i^2`$ is
$`d^2`$. The excess over the upper bound is therefore

```math
\frac{y^TQy-(H-t)}{\sum_i\Vert b_i\Vert ^2p_i}
=\mathrm{Cov}_w(f_i^2,s_i/p_i).
```

Both arguments increase strictly with $`c_i`$. Write the covariance as
half the weighted sum over pairs of the product of the two differences.
It is positive for $`k\ge2`$. The smallest eigenvalue stays at $`h`$ while
the largest exceeds $`H`$, so the condition number rises. With one active
eigenvalue the projection is simply $`db`$.

## The nearest adjustment with both bounds fixed

Interchanging $`P`$ and $`Q`$ makes both arguments decrease together.
The upper-only solution then violates the lower bound for $`k\ge2`$.
Neither multiplier can vanish at the joint optimum. Both bounds bind.

With two multipliers, stationarity gives

```math
x_i=\frac{b_i}{1+\alpha p_i+\beta s_i}.
```

For the reference $`db`$ to solve this equation, $`L=1/d-1`$ must satisfy

```math
\begin{aligned}
 &L(c_i-h)(H-c_i)\\
 &\quad=\alpha(H-c_i)+\beta(c_i-h)
\end{aligned}
```

at every active eigenvalue. A strictly concave quadratic and a line
cannot agree at three distinct points. Hence **three active eigenvalues
suffice for strictly smaller movement** even when both extremes stay
fixed. The threshold is sharp. For two eigenvalues the nonnegative
multipliers below give $`db`$ and certify its optimality.

```math
\begin{aligned}
\alpha&=L(c_1-h)(c_2-h)/(H-h),\\
\beta&=L(H-c_1)(H-c_2)/(H-h).
\end{aligned}
```

For one, set $`c_2=c_1`$ in the same formulas.

[An integer rank calculation](witnesses.py) verifies that
$`b,Cb,\ldots,C^{10}b`$ span all 11 dimensions in each of the 53
incompatible cases. These vectors span at most one dimension per active
eigenspace, so $`k=11`$. Coupling to each extreme eigenvector of $`C`$
forces strict separation. The two-dimensional restriction to that
vector and the first coordinate already extends past its eigenvalue.
Without such coupling an untouched eigenvalue can remain the largest
and the strict conclusion about conditioning need not hold.

## A fixed ratio and a variable scale

For a condition limit $`K=H/h`$ introduce a positive scale $`\ell`$.
The two matrix inequalities are affine in $`x`$ and $`\ell`$.

```math
\ell I\preceq M(x)\preceq K\ell I.
```

In these cases $`c_1 < t < c_{11}`$ with eigenvalues in increasing order.
The block $`C`$ restricts the scale to $`[c_{11}/K,c_1]`$. Zero cross
terms are feasible throughout. The feasible set is compact. The
minimizing vector is unique and uses the full ratio, since otherwise
a small step toward the infeasible $`b`$ would improve it.

At each interior scale [the solver](cap.py) projects onto the two
ellipsoids. For a given upper multiplier it increases the lower
multiplier just enough to meet the lower bound. Increasing the upper
multiplier cannot increase the upper quadratic form. To see this, add
the two optimality inequalities for the lower-constrained problems
at two different upper penalties. Only the penalty difference times
the difference of the quadratic forms remains. This permits nested
bisection.

At the endpoint $`\ell=c_1`$, the lower constraint forces $`x_1=0`$ in the eigenbasis. Dropping this coordinate from the optimality test would lose the contribution of $`b_1`$. We can recover it from a lower bound on the loss.

### A certificate of optimality

Take positive semidefinite matrices $`Y,Z`$ with
$`\mathrm{tr}Y=K\mathrm{tr}Z`$. Put $`D=Z-Y`$ and let $`r`$
be the first column of $`D`$ below its first entry. For every feasible
vector,

```math
\Vert x-b\Vert ^2\ge 2\langle D,M(b)\rangle-4\Vert r\Vert ^2.
```

Indeed, $`\langle D,M(x)\rangle\le0`$ by the two inequalities and trace
balance. Add twice that inner product to the squared loss and minimize
over unrestricted $`x`$ by completing the square. The minimum occurs at
$`x=b-2r`$. The inner product sums entrywise products.

To see how the solver uses the bound, at an interior scale write

```math
\begin{aligned}
 p&=(C-\ell I)^{-1}x,\\
 q&=(K\ell I-C)^{-1}x.
\end{aligned}
```

For multipliers $`\alpha,\beta`$ as above take the outer products of
$`(1,-p)`$ and $`(1,q)`$ with weights $`\alpha/2`$ and $`\beta/2`$ for
$`Y`$ and $`Z`$. Stationarity gives $`x=b-2r`$. Each positive weight
corresponds to a tight constraint, so the vector lies in the respective
kernel. Trace balance is the last requirement.

```math
\Delta=\alpha(1+\Vert p\Vert ^2)-K\beta(1+\Vert q\Vert ^2)=0.
```

Half of $`\Delta`$ is the scale derivative of the minimized half-squared
loss when the multipliers are unique. More generally it is a subgradient
from the matrix constraints. The loss is convex in scale by joint
convexity, so the sign guides bisection.

At $`\ell=c_1`$ use the reduced equations and complete $`q_1=0`$,
$`p_1=b_1/\alpha`$ when $`\alpha > 0`$. Stationarity now includes the
forced coordinate. **Its contribution to $`\Delta`$ is
$`b_1^2/\alpha`$.** If $`\Delta\le0`$, adding $`-\Delta/2`$ to $`Y`$ along
the forced coordinate restores trace balance without changing $`r`$ or
the kernel condition. At the other endpoint complete $`p_{11}=0`$,
$`q_{11}=b_{11}/\beta`$ when $`\beta > 0`$. For $`\Delta\ge0`$ add
$`\Delta/(2K)`$ to $`Z`$ along that coordinate. These tests supply
sufficient certificates. A rounded scale alone cannot identify a
boundary solution.

### Bounds on numerical error

[The checker](certify.py) uses rational arithmetic on the original
covariances. Congruence turns the test on $`M(db)-yI`$ into one on
$`B-y\,\mathrm{diag}(a/t,I)`$. Testing positive or negative definiteness
by integer elimination brackets both extreme eigenvalues without
rounding $`d`$. This encloses $`K`$ in $`[K_-,K_+]`$.

- For an upper bound on distance, move the numerical proposal slightly
  toward zero cross terms and an interior scale. Check both matrix
  inequalities strictly at the tighter ratio $`K_-`$.
- For a lower bound, build rational Gram matrices from approximate
  dual factors, rescale one to balance traces at the looser ratio
  $`K_+`$ and apply the inequality above.

Integer square roots enclose each distance. Taking medians of the lower
and upper percentage reductions separately bounds the true median.
[The intervals](intervals.csv) certify the reported movement and
savings for the ratio cap.

## Related methods

[Higham’s Schur complement note](https://nhigham.com/2023/06/01/what-is-the-schur-complement-of-a-matrix/)
gives the block test. [Higham, Strabić and Šego](https://eprints.maths.manchester.ac.uk/2470/)
restore definiteness along a line toward a chosen matrix, including
a fixed-block application. [Won, Lim, Kim and Rajaratnam](https://statistics.stanford.edu/technical-reports/condition-number-regularized-covariance-estimation)
constrain the condition number in covariance estimation. Here the target
variance and complementary block stay fixed and the loss measures
movement of the remaining covariances.

[Study and credits](README.md) · [Data and reproduction](REPRODUCE.md)
