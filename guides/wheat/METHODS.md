# Measuring drought overlap on a wheat map

On March 24, 2026, the share of mapped winter wheat in drought exceeded the share for spring wheat and durum by 54.76 percentage points. Comparing the two crops within counties and weighting each county by its combined wheat area reduces the gap to 0.89 points. That estimate is sensitive to the mix of counties, especially where little of one crop grows.

[Crop maps](README.md) · [March planting outlook](WEIGHTS.md) · [Rebuild from the agency files](#rebuild-from-the-agency-files)

## Crop cells and drought boundaries

The region comprises Montana, North Dakota, South Dakota and Minnesota.
Each of the 262 county rows in [cells.csv](data/cells.csv) records how
many 30 m grid centers fell in the county. Column prefixes `20260324_`
and `20260331_` restrict those counts to moderate or worse drought on
the indicated map. The last column counts locations in the three primary
wheat classes that met that condition on **both** dates.

- **Crop map.** USDA National Agricultural Statistics Service,
  [2025 Cropland Data Layer](https://data.nass.usda.gov/research-and-science/cropland/metadata/metadata-cdl25-fgdc-std-001-1998),
  published February 27, 2026. USDA resampled the 10 m classifications to
  30 m by [nearest neighbor](https://data.nass.usda.gov/research-and-science/cropland/sars1a).
  Count class 24 as winter wheat, 23 as spring
  wheat and 22 as durum. On March 24 the spring and durum rates separately
  were 23.15% and 33.70%. Pool by adding counts before dividing.
- **Drought.** Use the [U.S. Drought Monitor polygons](https://droughtmonitor.unl.edu/DmData/GISData.aspx)
  for [March 24](https://droughtmonitor.unl.edu/data/pdf/20260324/20260324_usdm.pdf)
  and [March 31](https://droughtmonitor.unl.edu/data/pdf/20260331/20260331_usdm.pdf), 2026.
  Union D1 through D4. D0 alone means abnormally dry and stays outside.
  These are regional assessments. A sharp line on the map cannot resolve
  conditions at an individual location.
- **Boundaries.** Use the U.S. Census Bureau’s
  [2025 TIGER/Line counties](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.2025.html).
  Project their NAD83 vertices and the WGS84 drought polygons into
  the crop grid’s equal-area coordinates (EPSG:5070). Subdivide long
  drought edges at intervals of at most 0.01° before projection. Assign
  each center once. Full county geometry includes water.

The map symbols group the original grid into 30.72 km squares. Each
combines four 512 × 512 blocks from [tiles.csv](data/tiles.csv), indexed
from zero at the top left of the crop layer. A square can cross a state
line. The marker sits at its center. The total disk area scales with the
crop count and the orange area with the count inside D1 or worse. The
[simplified state outlines](data/outlines.json) serve only the figures.

## Standardizing the county mix

Within a county, divide the number of cells in drought for each crop by the total cells of that crop. This gives two local rates. The regional comparison can then use either of two sets of weights.

- **As mapped.** Weight each county by its share of that crop’s cells. This is equivalent to dividing the regional count in drought by the regional total for that crop.
- **Same geography.** Weight each county by its share of the two groups’ combined wheat cells, using the same weights for both crops. This preserves the actual overlap for each group within the county. Assigning both groups the countywide drought rate would force the gap to zero.

For the state comparison, pool the counts by state before calculating rates or weights.

The study began with the [March planting scenario](WEIGHTS.md). The plan included a comparison by crop before the first overlay results were available. The common weights, boundary subsets and weekly changes are follow-up analyses.

| Winter minus spring and durum, percentage points | March 24 | March 31 |
|:---|---:|---:|
| As mapped, full region | 54.762 | 53.635 |
| Same state weights, full region | 5.612 | 4.618 |
| As mapped, 249 shared counties | 54.770 | 53.642 |
| Same state weights, 249 shared counties | 5.626 | 4.632 |
| Same county weights, 249 shared counties | 0.895 | 0.772 |
| Winter distribution for both groups | 1.135 | 0.743 |
| Spring and durum distribution for both groups | 0.830 | 0.780 |
| Same county weights, counties crossing D1 only | 5.629 | 3.889 |

The 249 counties contain 13,071,303 winter cells and 48,305,381 spring
and durum cells. The other 13 lack at least one group. An absent crop
has no local rate. A present crop with zero cells in D1 or worse has a
rate of zero.

### Counties with little of one crop

Sheridan County, Montana, has 723 winter cells and 1,295,102 spring and
durum cells. Its 2.11% weight still applies to both local rates. Requiring
at least 1,000 cells of **each** group removes Sheridan. The higher the
threshold, the less of the original region remains.

| Cells per group | March 24 gap | March 31 gap |
|:---|---:|---:|
| At least 100 (222 counties) | 0.90 | 0.77 |
| At least 1,000 (160 counties) | 0.72 | 0.58 |
| At least 10,000 (73 counties) | 1.11 | 0.94 |

Gaps are percentage points with the combined county weights recalculated
on each subset. The last row retains 91.65% of winter wheat cells but
just 52.78% of spring wheat and durum. The narrower sample puts the
March 24 gap above one point.

### Counties that straddle the drought boundary

A county crosses D1 when some grid centers lie on each side of the line,
regardless of crop. Among the shared counties, 65 met that condition on
March 24 and 74 on March 31. They accounted for 15.89% and 19.85% of the
respective weights. Multiplying the gap in those counties by their weight
recovers the full county comparison. All other counties contribute zero.

On March 24, only 55 of the 65 had **wheat** centers on both sides.
Restricting to those 55 gives a gap of 6.85 points. This narrower question
explains why a small regional difference need not hold locally.

## Changes between March 24 and March 31

Keep the 2025 classes fixed. The two drought maps include 22,043,388 of
the same wheat cells. Subtract this count from the March 24 total to
find exits and from the March 31 total to find entries.

| State | Entered | Left |
|:---|---:|---:|
| MT | 10,447 | 613,411 |
| ND | 0 | 0 |
| SD | 602,696 | 0 |
| MN | 5,257 | 0 |
| **Total** | **618,400** | **613,411** |

In total 1,231,811 classified cells changed status. The net increase
was 4,989 cells. A change in status can reflect a
revision to the assessed extent of drought. It says nothing about yield.

## Sensitivity to crop labels and grid alignment

Neighboring cells tend to share crops and drought conditions. An interval that treated 61,396,848 cells as independent trials would understate uncertainty. The checks below separate the effects of changing a crop definition, moving the grid and misclassifying a crop.

- **Crop definition.** Including the six explicit wheat double-crop
  classes (26, 225, 230, 234, 236, 238) adds 33,367 cells and changes
  the combined March 24 overlap from 36.902% to 36.887%. Buckwheat stays
  out. The crop split uses the three primary classes throughout.
- **Grid placement.** Taking every other row and column produces four
  60 m subsets. Their combined wheat rates run from 36.893% to 36.908%
  on March 24. Shifting the drought mask by one cell north, south, east
  or west gives 36.900% to 36.905%. See [the counts](data/sensitivity.json).
  These checks measure sensitivity to grid alignment only.
- **Classification.** In the [USDA accuracy assessments](https://data.nass.usda.gov/research-and-science/cropland/sarsfaqs2#common.6),
  question 7, the reference agreed with 23,899 of 26,802 Montana validation
  pixels labeled winter wheat and 49,326 of 57,689 North Dakota pixels
  labeled spring wheat. Minnesota durum had just 16 agreements in 63.
  These checks concern the native classification. They do not supply
  uncertainty intervals for the overlap or establish the next crop.

## Rebuild from the agency files

[The source list](sources.json) records URLs, sizes in bytes and SHA-256
checksums. The files are separate from the small tables here. A changed
file stops the rebuild. To use existing downloads, name them as in
`sources.json` and omit `--fetch`. Both rebuilds write to temporary
directories and compare their outputs byte for byte with the checked-in
data.

For the reporting tables, allow about 44 MB and Python 3.11 or later.

```sh
python3 rebuild.py reports \
  ../wheat-inputs --fetch
```

For the maps, allow about 1.98 GB for the archives plus a Python environment.
The pinned stack was tested with CPython 3.12.2 on Apple silicon.

```sh
python3.12 -m venv ../wheat-env
. ../wheat-env/bin/activate
python -m pip install \
  -r requirements.txt
python rebuild.py maps \
  ../wheat-inputs --fetch
python check_centers.py \
  ../wheat-inputs
python -m unittest
```

The [independent geometry check](check_centers.py) converts all cell centers in four counties back to longitude and latitude. It tests
membership against the source polygons directly. In Lincoln (MN),
Musselshell (MT), Renville (ND) and Hughes (SD), the crop counts and
drought counts for each crop matched. All-area counts differed by +6
centers in Musselshell and −13 in Renville. Straight segments between
vertices in the two coordinate systems can trace slightly different
boundaries.

[Agency credits](data/CREDITS.txt) · [U.S. Drought Monitor permissions](https://droughtmonitor.unl.edu/About/Permission.aspx)
