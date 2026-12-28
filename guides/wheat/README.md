# Wheat and drought in the Northern Plains

On March 24, 2026, moderate or worse drought covered **80%** of the
winter wheat area on USDA’s 2025 map of Montana, Minnesota and the Dakotas.
For spring wheat and durum together, the figure was **25%**. Weight both
groups by each county’s share of all mapped wheat and the gap falls to
**0.89 percentage points**.

Montana accounted for three quarters of the winter wheat. North Dakota held
more than half the spring wheat and durum. The U.S. Drought Monitor
showed no moderate or worse drought anywhere in North Dakota that week.

Orange shows moderate or worse drought (D1–D4). Blue shows the rest.
Larger dots mean more mapped wheat in a square about 31 km across.
Both maps use the same scale. The counts use the centers of 30 m cells.

**Winter wheat** · 10,457,922 of 13,071,512 mapped cells in drought

![Winter wheat in 2025. The largest cluster lies in north-central Montana, almost entirely inside the March 24 drought area.](winter.svg)

**Spring wheat and durum** · 12,198,877 of 48,325,336 mapped cells in drought

![Spring wheat and durum in 2025. The largest concentration stretches across North Dakota, outside the March 24 drought area.](spring_durum.svg)

Crop classes from USDA NASS, 2025 Cropland Data Layer. State outlines
derived from U.S. Census Bureau 2025 TIGER/Line counties.

The U.S. Drought Monitor is jointly produced by the National Drought
Mitigation Center at the University of Nebraska-Lincoln, the U.S.
Department of Agriculture, the National Oceanic and Atmospheric
Administration and NASA. Data courtesy of NDMC, via
[https://droughtmonitor.unl.edu](https://droughtmonitor.unl.edu/).

## Hold the geography fixed

Start with North Dakota. It accounts for 3.5% of winter wheat cells and
56.3% of spring wheat and durum cells. If the two groups followed the
same state distribution, North Dakota would count for **45.0% in each**,
its share of their combined area. Keep each crop’s own drought rate in
each state. Then repeat the calculation by county.

| March 24 | Winter vs. spring and durum | Gap in points |
|:---|---:|---:|
| As mapped | 80.01% vs. 25.24% | 54.76 |
| Same state mix | 40.08% vs. 34.47% | 5.61 |
| Same county mix | 37.55% vs. 36.66% | 0.89 |
| Boundary only | 75.31% vs. 69.68% | 5.63 |

Differences use unrounded shares. The county comparison keeps the 249
counties with both groups, covering 99.97% of the mapped wheat area.

**Why is the last gap larger?** In 184 of those counties every grid
center was on the same side of the drought line. Both rates must be
zero or both must be 100%. The last row keeps only the 65 counties
that cross the line. They carry 15.89% of the combined weight.
Their 5.63-point gap accounts for the entire
0.89 points across all 249 counties.

These are geographic comparisons. Crops rotate. A 2025 label cannot tell
us what occupied a field in March 2026 or which crop suffered more.

## A small net change hid two large moves

A week later the share in drought across the three wheat classes had
edged from 36.90% to 36.91%. Following the same cells across both maps
shows that 618,400 entered the drought area, mostly in South Dakota.
Another 613,411 left it, all in Montana. The difference was just 4,989.

[Methods and sensitivity checks](METHODS.md) ·
[What the March 31 planting report could tell us](WEIGHTS.md)

## Reproduce the numbers

Run these commands here with Python 3.11 or later. Both work offline.

```sh
python3 measure.py
python3 -m unittest
```

Use `python3 measure.py --detail` for the four-state index, the two
reporting years and the alternative classifications. Use `--json` for
unrounded estimates. The tests also rebuild both maps in memory.
[Rebuild from the agency files](METHODS.md#rebuild-from-the-agency-files)
to check the original overlap calculation.

Mateo Bodon contributed to the earlier four-person wheat outlook.
Codex carried out this separate geographic analysis and built the maps
and reproduction code.
