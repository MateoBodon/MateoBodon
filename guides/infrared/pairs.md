# Identical visible colors and different infrared readings

Two Sentinel-2 pixels in the same field recorded exactly the same red, green and blue values. Their near-infrared readings were **2,712 and 5,260**. Any rule that sees only the three visible readings and the field ID must give both pixels the same prediction.

The pair came from the fourth field in region D07 on August 25, 2020. A field here is a 960 m square in a satellite image. The visible readings were 379 in red, 595 in green and 414 in blue. Divide each recorded integer by 10,000 to obtain surface reflectance.

The midpoint, 3,986, makes the larger of the two errors as small as possible. It misses each reading by 1,274 units. Move the prediction either way and one error grows.

## Matches in the test fields

The D07 pair had the **largest** gap in the sample. The median absolute gap among matched pairs was 64 units. Of 801,792 pixels, only 8,684 (1.08%) shared all three visible readings with another pixel in their field.

| Pair | Readings | Gap |
|:--|:--|--:|
| Equal | 1,782 vs 1,782 | 0 |
| Middle | 2,824 vs 2,888 | 64 |
| Largest | 2,712 vs 5,260 | 2,548 |

The [observation file](reference/pair-summary.json) gives zero-based row and column positions within each central crop. Field numbers start at one in register order. Sort pairs by absolute gap, region, field and then the two positions in row-major order. The table shows the first, upper middle and last pairs in that ordering.

[Field counts](reference/pairs.csv) · [Calculation](pairs.py) · [Reconstruction study](README.md)

## Counting pairs

Take the central 96 × 96 pixels from each of the 87 held-out fields, the same area scored in the reconstruction study. Compare only pixels in the same field. Group them by the exact three visible readings before conversion or display. Count each unordered pair once. A triple shared by three pixels produces three pairs. This leaves 4,309 repeated triples and 4,444 pairs.

- In **4,388 pairs** the infrared readings differ. In 56 they agree. The median absolute gap over all pairs is 64 units. A total of 1,686 gaps reach 100 units, or 0.01 reflectance.
- Every field has at least one differing pair. Fields supply very different numbers of matches, from 5 to 287. The unequal share is 98.74% across matched pairs and 98.96% when each of the 24 regions gets the same weight.
- These are counts from one collection of summer scenes. Pairs share pixels, and neighboring pixels share terrain. A difference in stored values need not represent a meaningful physical difference. Neither sampling precision nor sensor accuracy follows from the number of digits in a file.

## The error a lookup table cannot avoid

Give the rule every answer in advance. Let it memorize a separate lookup table for each field. Within a group of identical colors it still has to give a single answer.

To get the most pixels exactly right, store the most common infrared reading in each group. The unavoidable misses in a group are its size minus that reading’s frequency. Adding across groups gives **4,319 misses**. Counting unequal pairs would overstate this minimum because several pairs can share a pixel.

To minimize squared error, store the mean infrared reading instead. For a group of size *n* with sum *S* and sum of squares *Q*, the smallest sum of squared errors is *Q* − *S*² / *n*. The code keeps those fractions exact. Add them for every group, divide by all 801,792 pixels, take the square root and convert to reflectance. The smallest root mean squared error is **0.001512**. Colors seen only once contribute zero to that lower bound.

This lower bound applies only to a lookup table on the observed sample. A model that sees neighboring pixels and a coarse infrared image can distinguish two pixels with the same recorded color. The [reconstruction experiment](interpretation.md) tests how much color adds when a model already sees that spatial context.

## Reproduce the counts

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
