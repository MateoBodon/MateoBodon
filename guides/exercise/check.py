"""Match the two-year put tree using expiry-only payoffs. No market data.

Use Python 3.11 or later. Prices are fractions of one dollar. The optional
--library check also uses the installed pyquant_pricer extension.
Use integers or fractions for direct calls, e.g. limit(Q("145.45")).
"""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

DISCOUNT = Q(16, 25)
FORWARD = Q(625, 4)
EARLY = Q(200, 3)  # Exercise at the lower node starts here.
NOW = Q(1600, 11)  # Exercise at the root starts here.
SWITCH = Q(1625, 2)  # Both tests require a one-dollar tolerance here.
THREE = (100, 125, 150)


def require(test, *context):
    if not test:
        raise AssertionError(context)


def put(k):
    """Backward induction. Each child has discounted weight 2/5."""
    if not 0 <= k <= 150:
        raise ValueError("strike outside the comparison")
    k = Q(k)
    weight = Q(2, 5)

    def step(s):
        hold = weight * (max(k - s / 2, 0) + max(k - 2 * s, 0))
        return max(k - s, hold)

    return max(k - 100, weight * (step(Q(50)) + step(Q(200))))


def transformed(k):
    """Call price *if* the put had been European."""
    k = Q(k)
    return put(k) + 100 - DISCOUNT * k


def limit(k):
    """Sharp lower limit without a stock ceiling, never attained."""
    if not 125 <= k <= 150:
        raise ValueError("choose a fourth strike between 125 and 150")
    return (54 - transformed(k)) / 2


def lower_bound(cap, earlier):
    """Necessary price tolerance from strikes earlier and 150."""
    cap, earlier = Q(cap), Q(earlier)
    if cap < 400 or not 100 <= earlier < 150:
        raise ValueError("need ceiling >= 400 and earlier strike in [100, 150)")
    return (54 * (cap - earlier) - transformed(earlier) * (cap - 150)) / (
        2 * cap - earlier - 150
    )


def fit(cap, extra=125):
    """Return the minimum error, binding strike and an attaining law.

    The optional strike lies in [125,150]. With extra=NOW the same law
    works for all strikes in [0,150]. An endpoint repeats a tested strike.
    """
    cap, extra = Q(cap), Q(extra)
    if not 125 <= extra <= 150:
        raise ValueError("extra strike outside [125, 150]")
    tests = sorted({100, 125, extra, 150})
    error, active = max((lower_bound(cap, j), j) for j in tests[:-1])

    # Specify a piecewise linear European put. On the lower part we
    # transfer 3e/80 of mass from 200/3 to 25, earning exactly e by 200/3.
    # Follow the upper edges of the price intervals up to the binding
    # strike. Then continue on a line through the lower edge at 150.
    prices = [(0, 0), (25, 0), (EARLY, put(EARLY) + error)]
    prices.extend((j, put(j) + error) for j in tests if j <= active)
    prices.append((cap, DISCOUNT * cap - 100))

    # A slope increase equals the discounted probability at the knot.
    law = {}
    slope = Q(0)
    for (k, p), (n, v) in pairwise(prices):
        after = Q(v - p) / (n - k)
        require(slope <= after <= DISCOUNT, cap, extra, k, slope, after)
        if slope < after:
            law[k] = (after - slope) / DISCOUNT
        slope = after
    law[cap] = 1 - slope / DISCOUNT
    return error, active, law


def price(law, strike):
    return DISCOUNT * sum(w * max(strike - s, 0) for s, w in law.items())


def check_law(law, cap):
    require(all(0 <= s <= cap and w > 0 for s, w in law.items()), law)
    require(sum(law.values()) == 1, law)
    require(sum(s * w for s, w in law.items()) == FORWARD, law)


def verify(cap, extra):
    cap, extra = Q(cap), Q(extra)
    error, active, law = fit(cap, extra)
    check_law(law, cap)
    strikes = set(THREE) | {extra}
    if extra == NOW:
        # Both curves are linear between these knots. Their maximum
        # absolute difference on each closed interval is at an endpoint.
        strikes |= {0, 25, EARLY} | {s for s in law if s <= 150}
    diffs = {k: price(law, k) - put(k) for k in strikes}
    require(max(map(abs, diffs.values())) == error, cap, extra, diffs)
    require(diffs[active] == error and diffs[150] == -error, diffs)
    require(error > limit(extra), cap, extra)
    if cap <= SWITCH:
        require(error == (1500 - cap) / (cap - 125), cap)
    elif extra in (125, 150):
        require(error == 1350 / (2 * cap - 275), cap)
    elif extra == NOW:
        require(error == 9 * cap / (11 * cap - 1625), cap)
    return error


def check_zero_rate_fit():
    """Keep the American tree. Change only the European financing terms."""
    law = {Q(25): Q(4, 25), EARLY: Q(6, 25), Q(100): Q(4, 25), NOW: Q(11, 25)}
    require(sum(law.values()) == 1 and min(law.values()) > 0)
    require(sum(s * p for s, p in law.items()) == 100)

    def european(k):
        return sum(p * max(k - s, 0) for s, p in law.items())

    def gaps(k):
        # Original tree: exercise today, or choose independently whether to
        # exercise after the first fall and after the first rise.
        def payoff(s):
            return max(k - s, 0)

        weight = Q(2, 5)
        down = (payoff(50), weight * (payoff(25) + payoff(100)))
        up = (payoff(200), weight * (payoff(100) + payoff(400)))
        policies = [payoff(100)] + [weight * (d + u) for d in down for u in up]
        value = european(k)
        return [value - price for price in policies]

    # Each policy and the European price are affine between these knots.
    # No policy beats the European price at either end. One policy attains
    # it at both ends, so the maximum equals it throughout the interval.
    knots = sorted({0, 25, 50, 100, 200, 400, *law})
    for left, right in pairwise(knots):
        a, b = gaps(left), gaps(right)
        require(min(a) == min(b) == 0, left, right)
        require(any(x == y == 0 for x, y in zip(a, b, strict=True)), left, right)

    # No further bends. Every gap has nonnegative slope and immediate
    # exercise has zero gap at 400 and zero slope thereafter.
    a, b = gaps(400), gaps(401)
    require(all(x <= y for x, y in zip(a, b, strict=True)))
    require(a[0] == b[0] == 0)
    for k, target in ((100, 20), (125, 34), (Q("145.45"), Q("45.452")), (150, 50)):
        require(european(k) == put(k) == target, k)


def library_check():
    import math

    import pyquant_pricer as qp

    p = qp.AmParams()
    p.type = qp.OptionType.Put
    p.spot, p.rate, p.dividend = 100, math.log(1.25), 0
    p.time, p.vol = 2, math.log(2)
    strikes = [Q(n, 100) for n in range(12500, 15001)] + [25, EARLY, 90, 100, NOW]
    for k in strikes:
        p.strike = float(k)
        calculated = qp.american_binomial(p, 2)
        require(
            math.isclose(calculated, float(put(k)), rel_tol=0, abs_tol=1e-12),
            k,
            calculated,
            put(k),
        )
    print("Two-step C++ prices agree at all tested strikes.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--library", action="store_true", help="also check Quant Pricer"
    )
    args = parser.parse_args()
    require([put(k) for k in THREE] == [20, 34, 50])
    require([transformed(k) for k in THREE] == [56, 54, 54])
    require(limit(NOW) == Q(9, 11))
    print("European fit with the original forward of 156.25 and discount factor of 0.64")
    print("Strike      American put    Transformed call")
    for k in (100, 125, NOW, 150):
        print(f"{str(k):>8} {str(put(k)):>15} {str(transformed(k)):>19}")

    # The alternative tree leaves the original down branch alone.
    pair = {25: Q(1, 4), EARLY: Q(3, 8), 100: Q(1, 4), 800: Q(1, 8)}
    check_law(pair, 800)
    for k in (0, 25, EARLY, 90, 100, 125, NOW):
        require(price(pair, k) == put(k), k)
    require(price(pair, 150) != put(150))

    cheap = Q(135275, 2)
    require(verify(cheap, 125) == Q(1, 100))
    print("\nMaximum stock     Three strikes    Whole interval")
    for u in (400, 800, SWITCH, 1000, 5000, cheap, 10**8):
        print(f"{str(u):>13} {str(verify(u, 125)):>17} {str(verify(u, NOW)):>17}")
    # Test the switch, strikes close to quotes and both sides of the kink.
    for u in (SWITCH - Q(1, 1000), SWITCH + Q(1, 1000), 10**12):
        for k in (
            125,
            130,
            NOW - Q(1, 10**8),
            NOW,
            NOW + Q(1, 10**8),
            150 - Q(1, 10**8),
            150,
        ):
            verify(u, k)
    cents = [Q(i, 100) for i in range(12500, 15001)]
    for k in cents:
        require(limit(k) == min((k - 125) / 25, 9 * (150 - k) / 50), k)
        verify(cheap, k)
    best = max(cents, key=limit)
    require(best == Q(14545, 100) and limit(best) == Q(409, 500))
    print(
        "\nAt that forward and discount factor, with no ceiling, the strongest "
        "cent strike is 145.45. Error must exceed 81.80 cents."
    )
    check_zero_rate_fit()
    print("At zero interest the European fit is exact at every nonnegative strike.")
    if args.library:
        library_check()


if __name__ == "__main__":
    main()
