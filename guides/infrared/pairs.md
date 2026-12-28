# Can a pixel’s visible color determine its infrared reading?

In 4,388 of the 4,444 pairs with the same recorded color, the near-infrared readings differed. An exact color match was rare. Only **8,684 of 801,792 pixels (1.08%)** shared all three visible readings with another pixel in the same field. Here a field means a 960 m square in an image.

Both readings come directly from Sentinel-2. The [reconstruction study](README.md) lets its models see neighboring pixels and a coarse infrared image. Here the only inputs are the field and one pixel’s recorded red, green and blue values.

[Field counts](reference/pairs.csv) · [Selected observations](reference/pair-summary.json) · [Calculation](pairs.py)

## Two pixels, one input

The largest difference came from field 4 of region D07, observed on August 25, 2020. Both pixels recorded 379 in red, 595 in green and 414 in blue. Their near-infrared readings were **2,712 and 5,260**. The values are recorded integers. In these files, dividing by 10,000 gives surface reflectance.

Any fixed rule that receives just those three numbers and the field ID must give both pixels the same answer. Even the midpoint, 3,986, misses each reading by 1,274 units. Move the answer either way and one miss grows. This is the largest gap, chosen after looking through the sample. The middle pair differs by just 64 units.

| Pair | Readings | Gap |
|:--|:--|--:|
| Middle | 2,824 vs 2,888 | 64 |
| Largest | 2,712 vs 5,260 | 2,548 |
| Equal | 1,782 vs 1,782 | 0 |

The [observation file](reference/pair-summary.json) records zero-based row and column inside the central crop. Fields start at 1 in register order. Sort pairs by absolute gap, region, field and then the two row-major positions. The display uses the upper middle pair, the last pair and the first pair.

## How often did it happen?

Take the central 96 × 96 pixels from each of the 87 held-out fields, the same area scored in the reconstruction study. Compare only pixels in the same field. Group them by the exact three visible readings before conversion or display. Count each unordered pair once. A triple shared by three pixels produces three pairs. This leaves 4,309 repeated triples and 4,444 pairs.

- In **4,388 pairs** the infrared readings differ. In 56 they agree. The median absolute gap over all pairs is 64 units. A total of 1,686 gaps reach 100 units, or 0.01 reflectance.
- Every field has at least one differing pair. Fields supply very different numbers of matches, from 5 to 287. The unequal share is 98.74% across matched pairs and 98.96% when each of the 24 regions gets the same weight.
- These are counts from one collection of summer scenes. Pairs share pixels, and neighboring pixels share terrain. A difference in stored values need not represent a meaningful physical difference. Neither sampling precision nor sensor accuracy follows from the number of digits in a file.

## What is the smallest possible error?

Give the rule every answer in advance. Let it memorize a separate lookup table for each field. Within a group of identical colors it still has to give a single answer.

To get the most pixels exactly right, store the most common infrared reading in each group. The unavoidable misses in a group are its size minus that reading’s frequency. Adding across groups gives **4,319 misses**. Counting unequal pairs would overstate this minimum because several pairs can share a pixel.

To minimize squared error, store the mean infrared reading instead. For a group of size *n* with sum *S* and sum of squares *Q*, the smallest sum of squared errors is *Q* − *S*² / *n*. The code keeps those fractions exact. Add them for every group, divide by all 801,792 pixels, take the square root and convert to reflectance. The smallest root mean squared error is **0.001512**. Colors seen only once contribute zero to that lower bound.

This is an in-sample limit on a particular class of lookup rules. It says little about the practical cost of omitting a band from a model that uses spatial context. The [separate reconstruction experiment](interpretation.md) tests a different question on the same images.

## Check the result

From `guides/infrared`, run `python3 pairs.py` with Python 3.10 or newer to check field counts, the two loss calculations and totals from the saved tables. This path needs only the standard library. The field table reports gaps in recorded image units. Its median can fall between integers. Its last column gives the minimum squared loss as an exact fraction.

For a check against the pixels, the following commands use Python 3.12, NumPy and pyproj. Expect roughly 131 MB of image ranges plus headers on an empty cache. The script requests only the test images in the [frozen register](index.json). It checks the decoded crops against their original hashes before matching pixels.

```sh
python3.12 -m venv .pair-env
. .pair-env/bin/activate
python -m pip install --only-binary=:all: numpy==2.5.5 pyproj==3.8.0
OPEN_COG_ACCESS=1 python -B pairs.py --rebuild
```

Omit `OPEN_COG_ACCESS=1` to use an existing cache offline. The rebuild checks all field summaries, the selected observations, the median and the loss bounds. A changed file or missing image stops the check.

Codex calculated the matches using the study’s public images. No lab imagery or model predictions enter the comparison.

Contains modified Copernicus Sentinel data 2020. [Sentinel data licence](https://cds.climate.copernicus.eu/licences/ec-sentinel) · [Sentinel-2 Level-2A](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html) · [Dataset and original protocol](PROTOCOL.md)
