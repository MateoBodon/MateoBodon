# Wheat and drought in the Northern Plains

On March 24, 2026, moderate or worse drought overlapped **80%** of the land mapped as winter wheat the year before in Montana, Minnesota and the Dakotas. For spring wheat and durum together, the share was **25%**. Most of the difference comes from where the crops grew. Give each county the same weight in both averages and the gap falls below one percentage point.

Montana accounted for three quarters of the winter wheat. More than half the spring wheat and durum grew in North Dakota, where the U.S. Drought Monitor recorded no moderate or worse drought that week.

## Drought on the 2025 crop map

Each dot represents a square about 31 km across. Its area shows the amount of mapped wheat on the same scale in both maps. Orange marks the portion in moderate or worse drought (D1–D4). Blue marks the rest.

**Winter wheat**

![Most winter wheat clusters in north-central Montana, almost entirely inside the March 24 drought area.](winter.svg)

**Spring wheat and durum**

![The largest concentration stretches across North Dakota, outside the March 24 drought area.](spring_durum.svg)

USDA’s 2025 Cropland Data Layer identifies the crops. Crops rotate, so the maps show where drought overlapped the previous year’s wheat. They cannot tell us what occupied a given field in March 2026 or how much a crop suffered.

Crop classes come from USDA NASS, 2025 Cropland Data Layer. State outlines derive from U.S. Census Bureau 2025 TIGER/Line counties.

The U.S. Drought Monitor is jointly produced by the National Drought Mitigation Center at the University of Nebraska-Lincoln, the U.S. Department of Agriculture, the National Oceanic and Atmospheric Administration and NASA. Data courtesy of NDMC, via [https://droughtmonitor.unl.edu](https://droughtmonitor.unl.edu/).

## Comparing the same places

North Dakota accounts for 3.5% of the winter wheat area and 56.3% of the spring wheat and durum area. To give the two groups the same geography, assign North Dakota its share of **all** mapped wheat, 45.0%, in both averages. Apply the same rule to the other three states, keeping each crop’s own drought rate within each state. Then repeat by county.

| March 24 | Winter vs. spring and durum | Gap |
|:---|---:|---:|
| As mapped | 80.01% vs. 25.24% | 54.76 |
| Same state weights | 40.08% vs. 34.47% | 5.61 |
| Same county weights | 37.55% vs. 36.66% | 0.89 |

Gaps are in percentage points and use unrounded shares. The county comparison covers the 249 counties with both groups, or 99.97% of the mapped wheat area.

In 184 counties, the whole county grid lay on one side of the drought boundary. Both crops therefore had the same rate, either zero or 100%. The other 65 counties account for the entire remaining difference. Within those counties the gap was **5.63 points**, but they carried only 15.89% of the total weight.

## A week of changes along the drought boundary

By March 31 the combined share in drought had edged from 36.90% to 36.91%. Tracking the same 30 m cells across both maps reveals two large shifts. In total, 618,400 wheat cells entered the drought area, mostly in South Dakota. Another 613,411 left it, all in Montana. The net increase was just 4,989 cells.

[County counts and methods](METHODS.md) · [The March planting outlook and the data available at the time](WEIGHTS.md)

## Reproduce the comparison

Run these commands in this directory with Python 3.11 or later. Both work offline.

```sh
python3 measure.py
python3 -m unittest
```

Use `python3 measure.py --detail` for alternative crop definitions and weights, or `--json` for unrounded estimates. The tests rebuild both maps in memory. To check the original overlap calculation, [rebuild from the agency files](METHODS.md#rebuild-from-the-agency-files).

Mateo Bodon contributed to the earlier four-person wheat outlook. Codex carried out this separate geographic analysis and built the maps and reproduction code.
