# How clipping changes a vegetation index

Two pixels about 32 metres apart in a Sentinel-2 image had vegetation indices of **−0.043 and +0.027**. The code that prepares images for training caps reflectance in each band. Applying those limits to the original measurements gave **+0.250 for both pixels**.

Across 3,046,400 pixels, clipping changed the index at 45,061 positions (1.48%). Only **33 crossed zero**. To preserve the original comparison, calculate the index before clipping.

![Pixel A had higher red reflectance, 54.64% against 50.09% in near infrared. In pixel B the order reversed, 70.44% against 74.28%. The software reduced both to 30% red and 50% near infrared.](clipping.svg)

## Why the sign can flip

The [normalized difference vegetation index](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/ndvi/) (NDVI) divides the difference between near-infrared and red reflectance by their sum. Call those measurements N and R. The sign of **(N − R) / (N + R)** tells you which band had higher reflectance.

The [training loader](https://github.com/MateoBodon/DiT-SR/blob/590927849b6360defc1dc1b559d4c964f2e0315f/datapipe/sen2naip_dataset.py#L116-L155) divides the recorded integers by 10,000. Its [normalization step](https://github.com/MateoBodon/DiT-SR/blob/590927849b6360defc1dc1b559d4c964f2e0315f/open_sr_utils/data_utils.py#L38-L64) sets a ceiling of 30% for red, green and blue, and 50% for near infrared. Each band maps to a number between −1 and +1. Every reading at or above its ceiling becomes +1.

Both pixels hit all four ceilings. Converting back to reflectance gives 30% red and 50% near infrared, so the index is (50 − 30) / (50 + 30) = **0.250**. Computing the index directly from the encoded values would give zero, because the two +1s represent different reflectance values.

In pixel A, red loses 24.64 percentage points and near infrared loses just 0.09. The order reverses. For positive measurements this happens exactly when **30% < N < R**. If N is at most 30%, the red ceiling cannot push a higher red reading below N. If N already exceeds R, the higher ceiling for N preserves that order.

A common 50% ceiling prevented all sign reversals, but it made 60 previously unequal red and infrared readings equal. Mapping all 15-bit values from 0 through 32,767 linearly onto [−1, +1] preserved every integer after reversing the scale and rounding. But 30% red would then map to about −0.82 instead of +1. A network trained on the original scale would need a separate evaluation.

## How often values merged

Near infrared exceeded its ceiling in **1.20%** of all pixels. The median across the 35 regions was just **0.039%**. One region, C09, accounted for 17,719 of the 36,611 readings above 50%.

| Band | Above limit | At limit |
|:--|--:|--:|
| Red | 8,592 | 86 |
| Green | 565 | 0 |
| Blue | 312 | 1 |
| Near infrared | 36,611 | 350 |

Losing part of one reading rarely erased every difference between two pixels. The calculation groups pixels within each 160 × 160 window by their four encoded values. In 27 of 119 windows, at least one group contained different original readings. Those groups contained **910 pixels**, about 0.03% of the sample.

The [training configuration](https://github.com/MateoBodon/DiT-SR/blob/590927849b6360defc1dc1b559d4c964f2e0315f/configs/realsr_DiT.yaml#L110-L125) calls for a 64 × 64 input. Of 1,119,671 possible placements, 74,445 contained at least one such pair. Only 1,376 contained a pair with opposite original NDVI signs. E07 accounted for 416 of those placements and E11 for the other 960. Adjacent crops overlap heavily, so the placements are not independent observations.

<details>
<summary>Pixel locations and example selection</summary>

The example has the largest near-infrared gap among pairs with identical encodings that fit inside one 64 × 64 crop. The two pixels are one row and three columns apart on a 10 m grid. In the first window of E11 on June 15, 2020, pixel A is at row 76, column 146 and pixel B at row 77, column 143. Both counts start at one.

| Band | Pixel A | Pixel B |
|:--|--:|--:|
| Red | 54.64% | 70.44% |
| Green | 40.96% | 67.08% |
| Blue | 37.04% | 62.56% |
| Near infrared | 50.09% | 74.28% |

The original near-infrared values differ by 24.19 percentage points. Any rule that uses only the four encoded values at one position must give the two pixels the same answer. Even the midpoint misses each by 12.095 points. A model that sees neighboring pixels has more information.

Two other comparisons help isolate the effect. Without the crop restriction the largest gap was 24.25 points, but the pixels were 129 columns apart. Requiring identical *original* visible readings within a possible crop left a maximum gap of 8.84 points in C09. Only the infrared ceiling was needed to merge that pair.

</details>

## Reproduce the comparison

This separate calculation uses all 35 training regions from the [public reconstruction study](README.md). It applies the arithmetic to native 10 m measurements with zero offset and a scale of 0.0001. Every cell in the 20 m scene mask had to be classified as vegetation, non-vegetated land or water. At most 20% could be water. Those flags can miss contamination. A sign change alone says nothing about whether a land-cover classification was wrong.

From `guides/infrared`, use Python 3.12 with NumPy 2.5.5 and pyproj 3.8.0. Run `python -B verify_source.py` to check the files. The [calculation](clipping.py) uses the same [image register](index.json) and [byte-range reader](rangeio.py) as the reconstruction study.

- **Offline.** Run `python -B clipping.py` to check the [regional totals](reference/clipping.json) and round trips on every 15-bit code. The [chart script](clipping_figure.py) needs only the standard library. Run `python -B clipping_figure.py > check-clipping.svg` and compare it with [the published chart](clipping.svg).
- **One region.** Run `OPEN_COG_ACCESS=1 python -B clipping.py --region E11` to read about 6.4 MB and verify both pixels.
- **All regions.** Run `OPEN_COG_ACCESS=1 python -B clipping.py --rebuild` to verify the report against about 195 MB of public image ranges. The program checks the source bytes, masks, measurements and selection of each example. Omit `OPEN_COG_ACCESS=1` to use only cached data.

## Sources and contributions

Mateo Bodon worked on image alignment and four-band adaptation at Yale. Codex ran this independent check of the [ESAOpenSR transform](https://github.com/ESAOpenSR/opensr-model/blob/be09c389e88b5676a1942e794bec21643171a0aa/opensr_model/utils.py) on public images. No lab images or trained models enter the calculation.

Contains modified Copernicus Sentinel data 2020. [Public Level-2A imagery](https://registry.opendata.aws/sentinel-2-l2a-cogs/) · [Band definitions and scene classes](https://docs.sentinel-hub.com/api/latest/data/sentinel-2-l2a/) · [Sentinel licence](https://cds.climate.copernicus.eu/licences/ec-sentinel)
