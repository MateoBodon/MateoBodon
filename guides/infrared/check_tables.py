"""Recheck the saved table and all five decisions with Python 3 and NumPy. No imagery or network."""

from pathlib import Path
import csv, json, math, statistics

if not __debug__:
    raise SystemExit("Use unoptimized Python for checks.")
import numpy as np

R = Path(__file__).resolve().parent / "reference"


def read(name):
    with (R / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def check(a, b):
    if a is None or b is None:
        assert a is None and b is None
    else:
        assert math.isclose(float(a), float(b), rel_tol=1e-10, abs_tol=1e-12), (a, b)


def compare(values, expect):
    def visit(v, t):
        if isinstance(v, (float, int)) and not isinstance(v, bool):
            check(v, t)
        else:
            assert v == t, (v, t)

    if isinstance(values, list):
        assert len(values) == len(expect)
    for k, v in enumerate(values) if isinstance(values, list) else values.items():
        visit(v, expect[k])


def selection():
    points = read("validation.csv")
    mean = points.pop()
    assert mean["region"] == "Mean"
    assert len({s["region"] for s in points}) == len(points) == 10
    stats = {k: statistics.mean(float(p[k]) for p in points) for k in mean if k != "region"}
    compare(stats, mean)
    lowest = lambda options: min(options, key=stats.get)
    arms = {
        key: lowest([key + "_" + str(n) for n in (512, 1024, 1536)])
        for key in ("multi", "nir", "masked")
    }
    linear = {str(d): lowest(["lin" + str(d) + "_" + str(i) for i in range(4)]) for d in (1, 4)}
    control = lowest(
        [
            "replicate",
            "linear",
            "cubic",
            "back1",
            "back2",
            "back4",
            "back8",
            linear["1"],
            arms["nir"],
        ]
    )
    short = lowest(["replicate", "linear", "cubic", "back1", "back2", linear["1"], arms["nir"]])
    names = {arms["nir"]: "nir"}
    return (
        {arm: int(v.split("_")[-1]) for arm, v in arms.items()},
        linear,
        names.get(control, control),
        names.get(short, short),
        set(s["region"] for s in points),
    )


def analysis():
    steps, penalties, control, short, validation = selection()
    plan = json.loads((R / "choices.json").read_bytes())
    assert (steps, penalties, control, short) == (
        plan["step"],
        plan["ridge"],
        plan["control"],
        plan["short_control"],
    )
    print("Validation comparator", control, "· selected updates", steps)
    expected = json.loads((R / "decision.json").read_bytes())
    observations = read("regional-measures.csv")
    table = {}
    for v in observations:
        k = v["condition"], v["region"], v["estimator"]
        assert k not in table, "duplicated measurement"
        table[k] = v
    regions = sorted(set(v["region"] for v in observations))
    source = read("regions.csv")
    assert set(regions) == {
        v["region"] for v in source if v["split"] == "test" and v["windows"] != "0"
    }
    assert len(regions) == 24 and not (set(regions) & validation)
    assert len(observations) == 24 * (2 * 21 + 2 * 12)
    for state, methods in expected["means"].items():
        for name, value in methods.items():
            series = [float(table[state, k, name]["rmse"]) for k in regions]
            check(statistics.mean(series), value)
    draws = np.random.Generator(np.random.PCG64(271828)).integers(
        len(regions), size=(20000, len(regions))
    )

    def paired(method=control, metric="rmse", state="nominal", answer=None):
        def series(n):
            return [float(table[state, r, n][metric]) for r in regions]

        a, b = series("multi"), series(method)
        diffs = [x - y for x, y in zip(a, b, strict=True)]
        sim = np.take(np.array(diffs), draws).mean(1)
        sim.sort()

        # Explicit linear interpolation between order statistics.
        def q(p):
            x = (len(sim) - 1) * p
            i = int(x)
            return float(sim[i] + (x - i) * (sim[i + 1] - sim[i]))

        result = dict(
            estimate=statistics.mean(a),
            comparator=statistics.mean(b),
            difference=statistics.mean(diffs),
            relative=statistics.mean(diffs) / statistics.mean(b),
            median=statistics.median(diffs),
            wins=sum(t < 0 for t in diffs),
        )
        bounds = [q(0.025), q(0.975)]
        if answer:
            compare(result, answer)
            compare(bounds, answer["interval"])
            compare(dict(zip(regions, diffs)), answer["by_region"])
        return dict(**result, bounds=bounds)

    p = paired(answer=expected["primary"])
    mono = paired("nir", answer=expected["neural"])
    masked = paired("masked", answer=expected["masked"])
    cubic = paired("cubic")
    spectral = [
        paired(metric=m, answer=expected[e]) for m, e in [("ndvi_mae", "ndvi"), ("angle", "angle")]
    ]
    for m, e in [("edge_rmse", "edge"), ("consistency", "forward")]:
        paired(metric=m, answer=expected[e])
    sensitivity = {
        k: paired(state=k, answer=expected["sensitivity"][k]) for k in ("inner", "box", "soft")
    }
    paired(method=short, state="inner", answer=expected["inner_short"])
    first = p["bounds"][1] < -0.0001 and p["relative"] <= -0.01 and mono["bounds"][1] < 0
    visible = first and masked["bounds"][1] < 0
    spectra = all(q["bounds"][1] <= 0 for q in spectral)
    robust = all(sensitivity[k]["difference"] <= 0 for k in ("box", "soft"))
    gates = dict(
        primary=first,
        visible_attribution=visible,
        spectral=spectra,
        blur=robust,
        recommend=visible and robust and spectra,
    )
    assert gates == expected["gates"]
    print(
        f"Four bands vs bicubic: {cubic['relative']:+.2%}, lower error in {cubic['wins']}/24 regions."
    )
    print(
        f"Four bands vs selected control: {p['relative']:+.2%}, lower error in {p['wins']}/24 regions."
    )
    print(
        f"Mean paired difference {p['difference']:+.8f}  |  95% interval {p['bounds'][0]:+.8f} to {p['bounds'][1]:+.8f}"
    )
    print("Decisions agree with the frozen report.", gates)
    print("Contains modified Copernicus Sentinel data 2020.")
    return p


if __name__ == "__main__":
    analysis()
