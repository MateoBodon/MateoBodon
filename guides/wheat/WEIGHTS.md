# The March 2026 wheat planting outlook

The March 31 planting report met the acreage condition for raising the outlook’s assessment of spring planting risk. The drought index fell short. At the time of the report, the published rule gave a drought reading of **29.13%** against a threshold of **more than 35%**.

The team’s [March wheat outlook](https://github.com/MateoBodon/wheat_project/blob/f6a1a33cb740c10de517bfad93630532dfc162e1/docs/scenario_definitions.md?plain=1#L22-L33) required both conditions. At [noon Eastern on March 31](https://data.nass.usda.gov/data-and-statistics/calendar/release/6334), USDA reported [43.775 million acres](https://esmis.nal.usda.gov/sites/default/release-files/795840/pspl0326.pdf#page=10) of U.S. all-wheat planting intentions, below the ceiling of 45 million acres. That total includes wheat planted the previous fall.

The newest drought map available that day showed conditions on March 24. The map dated March 31 arrived on April 2 and would have given 31.01%. This reconstruction uses public archives. It establishes how the published rule evaluates the inputs, without assuming which files the team held or what decision it made.

## Data available at the release

The U.S. Drought Monitor reports conditions as of Tuesday and published these maps the following Thursdays. Each entry below is the share of a state’s area in moderate or worse drought (D1–D4).

| State | [March 24](https://droughtmonitor.unl.edu/data/pdf/20260324/20260324_usdm.pdf) | [March 31](https://droughtmonitor.unl.edu/data/pdf/20260331/20260331_usdm.pdf) |
|:---|---:|---:|
| North Dakota | 0.00% | 0.00% |
| South Dakota | 42.27% | 51.58% |
| Montana | 66.70% | 65.58% |
| Minnesota | 33.88% | 34.45% |

The outlook assigns [relative weights](https://github.com/MateoBodon/wheat_project/blob/f6a1a33cb740c10de517bfad93630532dfc162e1/src/wheat_project/ingest/drought.py#L36-L72)
of 13, 7, 7 and 5 in that order. The [calculation](https://github.com/MateoBodon/wheat_project/blob/f6a1a33cb740c10de517bfad93630532dfc162e1/src/wheat_project/ingest/drought.py#L149-L170)
divides the weighted sum by 32. For March 24 that gives 29.1309375%,
which matches the outlook’s 29.1% at its displayed precision.

## The effect of different regional weights

Neither map shows moderate or worse drought in North Dakota. It carries 40.6% of the weight in the outlook and less than 19% by land and water area. Giving each state equal weight would already put the March 24 average above 35%.

| Four-state calculation | March 24 | March 31 |
|:---|---:|---:|
| Original index | 29.13% | 31.01% |
| Equal weight per state | 35.71% | 37.90% |
| Combined area share | 42.00% | 43.58% |
| States, 2026 planting intentions | 31.79% | 32.38% |
| States, 2025 reported acres | 31.51% | 32.09% |
| Counties, 2025 reported acres | 35.75% | 36.04% |
| Counties, 2024 reported acres | 34.94% | 35.26% |

The 35% cutoff belongs only to the first row. The others answer
different questions. The intentions row uses the March 31 report
for **both** dates, so it could not have been calculated on March 26.
The four state figures were 5,835, 1,340, 4,850 and 1,040 thousand acres.

For the last three rows, start with the U.S. Department of Agriculture,
Farm Service Agency’s [January acreage releases](https://www.fsa.usda.gov/tools/informational/freedom-information-act-foia/electronic-reading-room/frequently-requested/crop-acreage-data)
for crop years 2025 and 2024. Sum the wheat rows (code 0011) across
uses, counting planted plus failed acres once. The four states total
13.94 million and 14.15 million reported acres respectively. The same
acre can count for grain and grazing. A reporting county label need
not locate an individual field. These totals supply weights.

Use the [U.S. Drought Monitor cumulative areas](https://droughtmonitor.unl.edu/About/AbouttheData/StatisticsExplanation.aspx).
Divide D1 by the sum of None and D0, which covers the whole area. For
the reported-acre comparison, sum the county areas to get state areas.
In the API, D1 already includes the more severe categories.

### County codes and missing acreage

Matching county codes literally drops 224,748.66 reported acres from the 2024 weights. It changes the March 24 result from **34.94% to 35.39%**.
[The crosswalk](reporting.py) combines the [Minnesota subdivisions](https://www.fsa.usda.gov/Internet/FSA_File/1-cm_r03_a80.pdf#page=462)
and accounts for a [South Dakota name and code change](https://www.census.gov/programs-surveys/geography/technical-documentation/user-note/tiger-geo-line/2015.html).

| FSA label | FSA code | Drought Monitor county code |
|:---|---:|---:|
| West Otter Tail | 27112 | 27111 |
| West Polk | 27120 | 27119 |
| South St. Louis | 27138 | 27137 |
| Shannon | 46113 | 46102 |

The corresponding Minnesota halves already use the destination codes.
The rebuild checks crop names, county labels, state totals and the
national wheat totals against both workbooks.

## Drought on mapped wheat fields

[The grid comparison](README.md) holds the same 61,396,848 mapped wheat
cells fixed. Assign each cell its state’s drought area share, then its
county’s share, then check its center against the boundary directly.

| 2025 wheat map | March 24 | March 31 |
|:---|---:|---:|
| State average assigned to each wheat cell | 31.66% | 32.16% |
| County average assigned to each wheat cell | 36.19% | 36.34% |
| Direct overlap | 36.90% | 36.91% |

These three rows use one Census grid throughout. It includes water and
differs from the published U.S. Drought Monitor area totals. For example,
the Minnesota grid spans about 86,943 square miles compared with 84,381
in the state table.

Montana accounts for 37.58% of these wheat cells and 21.875% of the
original index. On March 24 the direct overlap for Montana wheat was
91.76%, compared with 66.70% for the state’s area in the published table.
The crop layer uses Farm Service Agency reference
data, so agreement with reported acreage would not independently validate
the classification.

[Agency credits](data/CREDITS.txt) · [Methods and source files](METHODS.md)
