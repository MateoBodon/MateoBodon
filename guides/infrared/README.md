# Near-infrared reconstruction from Sentinel-2

The infrared-only model had lower reconstruction error than the four-band model in **19 of 24 test regions**. Mean error was 0.35% higher with four bands, though the 95% interval for the difference includes zero. Both models beat bicubic interpolation in every region.

The experiment starts with Sentinel-2 measurements on a 10 m grid. Blurring each band and averaging four-by-four blocks simulates a 40 m observation. One model sees only the coarser near-infrared band. The other also sees red, green and blue at the same resolution. Both try to recover the original 10 m near-infrared measurements. This test cannot assess detail finer than 10 m.

Bars to the left of zero favor four bands. In region E08, root mean squared error (RMSE) fell from 17,270 millionths of surface reflectance with infrared alone to 16,711 with four bands. That drop of 559 exceeded the other four decreases combined.

![Regional differences in RMSE, from the largest decrease in E08 (−559) to the largest increase in D07 (+452), in millionths of reflectance. Five differences are negative and nineteen are positive.](regions.svg)

## Isolating the contribution of color

The infrared-only network had slightly more parameters. For a closer comparison, a third network kept the four-band architecture, initialization and training samples but received zeros for all three standardized color inputs. Restoring color lowered error in seven of 24 regions against this masked network.

| Method | Mean RMSE |
|:--|--:|
| Infrared alone | 17,249 |
| Color masked | 17,287 |
| Four bands | 17,310 |
| Bicubic | 18,774 |

The table and chart use **millionths of surface reflectance**. Each region has equal weight, regardless of how many image windows it supplies. The chart orders regions by the difference before rounding.

<details>
<summary>Paired differences and 95% intervals</summary>

Subtract each alternative’s error from four-band error within a region. Negative differences favor four bands. The intervals use the same units as the table and measure variation across regions with the models held fixed.

- Against infrared alone, the difference was +61 (−12 to +124).
- Against the masked network, it was +23 (−45 to +81).
- Against bicubic interpolation, it was −1,464 (−1,823 to −1,130).

</details>

## Color and surface reflectance

Two [pixels with identical visible color](pairs.md) differed by 25.48 percentage points in near-infrared reflectance. Neighboring pixels can supply information that a single color measurement misses.

Even with all four bands, the choice of scale matters. A [separate check](clipping.md) shows how clipping the measurements in a four-band adaptation of DiT-SR can reverse the sign of a vegetation index. In the reconstruction study above, [errors in red and infrared](interpretation.md#when-two-errors-cancel) sometimes offset each other in the same index.

[Sampling and results](interpretation.md) · [Original protocol](PROTOCOL.md) · [Validation scores](reference/validation.csv) · [Regional measurements](reference/regional-measures.csv) · [Site register](reference/regions.csv)

## Check the published scores

You can check the model choice, paired differences and uncertainty from the saved tables without downloading an image. Start in `guides/infrared` with Python 3.12 and a POSIX shell. Leave assertions enabled.

1. Check the files with `python3.12 -B verify_source.py`. It compares each file with the [source manifest](SHA256SUMS).
2. Create an environment with `python3.12 -m venv .venv` and activate it with `. .venv/bin/activate`. Install the only dependency for this check with `python -m pip install --only-binary=:all: numpy==2.5.5`.
3. Run `python -B check_tables.py`. The script selects the comparator and model settings on ten validation regions before it evaluates the 24 test regions.

Expect a mean difference of **+0.00006092** in reflectance and a paired 95% interval from **−0.00001171 to +0.00012415**. In the chart’s units, that is about +61 millionths, with an interval from −12 to +124. The spectral safeguard passed. The comparison missed the planned thresholds for improving on infrared alone, attributing a gain to color and retaining it across blur settings.

To redraw the chart from the [saved comparison](reference/decision.json), run `python -B figure.py --out check.svg`. The command `cmp check.svg regions.svg` should print nothing. The chart needs only the Python standard library.

## Reconstruct one region

You can run the saved models on one of the 24 test regions without training software or a GPU. In the same environment, install the coordinate library with `python -m pip install --only-binary=:all: pyproj==3.8.0` and run `python -B -m unittest test_replay`.

Run `OPEN_COG_ACCESS=1 python -B sample.py A03` to read about 5.6 MB of public image data. The script checks the four bands against the original register and runs the four convolutional layers in NumPy. Omit `OPEN_COG_ACCESS=1` to reuse a local cache.

For A03, expect 0.00708845 for four bands and 0.00701152 for infrared alone. The difference rounds to **+77 millionths** on the chart. The script checks each score to 0.0000001 reflectance. Substitute `E08` or `D07` to inspect the largest decrease or increase in error.

## Rebuild the experiment

The reference build used macOS arm64, CPython 3.12.2 and one CPU thread. Wheels, timing and numerical results can vary elsewhere. Plan space for the environment, the image cache, reconstructed arrays and the trained models. The selected byte ranges alone total about 382 MB, including TIFF headers and classification masks.

<details>
<summary>Environment, original scenes and training commands</summary>

Use a fresh copy. In a new POSIX shell, start in `guides/infrared` and stop at the first error. Keep the same environment for all stages.

1. Run `python3.12 -B verify_source.py`, create the environment with `python3.12 -m venv .venv` and activate it with `. .venv/bin/activate`.
2. Install the [full environment](requirements.txt) with `python -m pip install --only-binary=:all: -r requirements.txt`.
3. Limit the numerical libraries to one thread. Run `export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1` followed by `export VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PROJ_NETWORK=OFF`.
4. Run `python -B -m unittest test_pipeline test_measure test_replay`. To check anonymous access to the first training site, run `OPEN_COG_ACCESS=1 python -B reconstruct.py --first-training-site`.

### Inputs

Run `OPEN_COG_ACCESS=1 python -B reconstruct.py`, then `python -B audit.py`. The full reconstruction uses the original scene IDs, tiles and pixel positions. It also reads the classification mask and checks a second decoder. The audit covers headers, dimensions, registration, offsets, band order, entity tags, compressed bytes and decoded values. A changed image can stop the rebuild. The saved tables remain usable even if a scene disappears.

### Training and evaluation

The order matters. Each seal records the inputs to the next stage so an accidental change is easier to identify. Anyone with file access can still inspect the observations.

1. Record the code and input register with `python -B seal.py training`, then train with `python -B learn.py`.
2. Record all 27 checkpoints with `python -B seal.py validation`. Run `python -B validate.py` to choose settings and `python -B inference.py` for predictions.
3. Record the selected settings and scoring code with `python -B seal.py evaluation`. Score once with `python -B evaluate.py --evaluate-frozen-test`. Evaluation stops if the directory already contains test results.
4. Run `python -IB verify_measurements.py > readback.json`. Compare `readback.json` with `holdout/decision.json`. The independent scorer checks this cohort and its validation winner using explicit matrices for blur and interpolation and a second formula for the spectral angle. It also repeats the exploratory check with measured color.
5. Run `python -B display.py` to render the indexed-color comparisons for every test field in `figures`. In the reference environment, `python -B verify_source.py --compare` checks the validation table and five test artifacts byte for byte. Investigate differences before interpreting the results.

</details>

## Data and models

- [Evidence and limits](interpretation.md) covers the sampling failure, fixed comparators, training effort, spectral diagnostics and sensitivity checks.
- [Search records](selection) preserve the catalog addresses, ordered attempts and reasons for exclusion at 72 locations. [Source register](index.json) describes the 69 accepted locations. [Acquisition code](acquire.py) documents the original search. Rebuilds use [reconstruct.py](reconstruct.py) to retrieve the original scenes even if the catalog order changes.
- [Independent measurement record](reference/independent.json) includes the original comparison and the later color sensitivity check. [Timing observations](reference/timing.json) refer only to one host. [SHA256SUMS](SHA256SUMS) covers the shipped files. The three historical SHA-256 lists under `reference` describe the original experiment layout.
- The nine distributed checkpoints were trained for this study. No lab code or imagery, third-party weights or original satellite acquisitions are included.

## Sources and contributions

Mateo Bodon’s earlier work adapting a four-band model at Yale motivated the question. Codex designed and ran this separate study from public Sentinel-2 data. The results apply to the networks trained here.

Contains modified Copernicus Sentinel data 2020. Contains modified Copernicus Sentinel data 2021.

The [Sentinel-2 Level-2A GeoTIFFs](https://registry.opendata.aws/sentinel-2-l2a-cogs/) were located through [Earth Search](https://earth-search.aws.element84.com/v1). See the [Sentinel data licence](https://cds.climate.copernicus.eu/licences/ec-sentinel), [product notes](https://sentiwiki.copernicus.eu/web/s2-products) and [band and scene-classification descriptions](https://docs.sentinel-hub.com/api/latest/data/sentinel-2-l2a/). The blur-and-average experiment draws on [Lanaras and colleagues](https://arxiv.org/abs/1803.04271). The blur settings, input bands, network and sampling frame here are specific to this study. No endorsement is implied.
