# Near-infrared reconstruction from Sentinel-2

A network that used visible color and near-infrared beat bicubic interpolation in all 24 test regions. So did a network that saw infrared alone. **Adding red, green and blue reduced near-infrared error in five regions and raised it in nineteen.** Mean error rose by 0.35%, with a paired 95% interval for the difference that includes zero.

The experiment starts with measured Sentinel-2 reflectance on a 10 m grid. Blurring each band and averaging four-by-four blocks simulates a coarser 40 m observation. Each network tries to recover the original near-infrared readings at 10 m. Those measurements give us a reference for scoring. The design cannot assess detail finer than 10 m.

![Four-band minus infrared-only error across 24 regions. E08 showed the largest reduction in error, D07 the largest increase. The bars are sorted by the difference.](regions.svg)

## Isolating the contribution of color

The infrared-only network had slightly more parameters. For a closer comparison, a third network kept the four-band architecture, initialization and training samples but received zeros for all three standardized color inputs. Restoring color lowered error in seven of 24 regions against this masked network.

| Method | Mean RMSE |
|:--|--:|
| Infrared alone | 17,249 |
| Color masked | 17,287 |
| Four bands | 17,310 |
| Bicubic | 18,774 |

Scores are in **millionths of surface reflectance**. Each region contributes one root mean squared error (RMSE), regardless of how many image windows it supplies. The comparison averages these regional scores.

<details>
<summary>Paired differences and 95% intervals</summary>

Subtract each alternative’s error from four-band error within a region. Negative differences favor four bands. The intervals use the same units as the table and measure variation across regions with the models held fixed.

- Against infrared alone, the difference was +61 (−12 to +124).
- Against the masked network, it was +23 (−45 to +81).
- Against bicubic interpolation, it was −1,464 (−1,823 to −1,130).

</details>

The [spectral comparison](interpretation.md#when-two-errors-cancel) shows how an error in red can offset an error in infrared in a vegetation index. A separate [pixel comparison](pairs.md) finds two pixels with identical recorded color and an infrared difference of 0.2548 reflectance.

[Sampling and results](interpretation.md) · [Original protocol](PROTOCOL.md) · [Validation scores](reference/validation.csv) · [Regional measurements](reference/regional-measures.csv) · [Site register](reference/regions.csv)

## Check the published scores

The quickest check needs the saved tables and NumPy. It reselects the comparator and model settings on ten validation regions, then recalculates the paired intervals. The 24 test regions enter only after model selection.

Use Python 3.12 without optimization because the tests rely on assertions. In a POSIX shell, start in `guides/infrared` at the revision you want to check.

```sh
python3.12 -B verify_source.py
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: numpy==2.5.5
python -B check_tables.py
```

No images or network access are needed after installing NumPy. Expect a mean difference of **+0.00006092** against infrared alone and an interval from **−0.00001171 to +0.00012415**. The spectral safeguard passed. The experiment missed the planned thresholds for improving on infrared alone, attributing a gain to color and retaining that gain across blur settings. It therefore gave no basis to recommend adding color.

## Reconstruct one region

A single-region check runs the saved models on the original observations without a GPU or training software. In the same environment, request region A03.

```sh
python -m pip install --only-binary=:all: pyproj==3.8.0
python -B -m unittest test_replay
OPEN_COG_ACCESS=1 python -B sample.py A03
```

The script requests about 5.6 MB of public image data for A03, checks the four bands against the original register and runs all four convolutional layers in NumPy. It accepts only the 24 test IDs. Omit `OPEN_COG_ACCESS=1` to reuse a local cache. The full rebuild below also reads the classification mask and uses a second decoder.

A03 sits just below the middle of the chart’s ordering. Expect 0.00708845 for four bands and 0.00701152 for infrared alone. The script checks each score to 0.0000001 reflectance. Use E08 and D07 to inspect the largest improvement and the largest increase in error.

## Rebuild the experiment

For a clean run, begin with a fresh copy. The reference build used macOS arm64, CPython 3.12.2 and one CPU thread. The [pinned packages](requirements.txt) document that environment. Wheels, timing and numerical results can vary elsewhere. Allocate space for the environment, a local cache, reconstructed arrays and model outputs. The selected byte ranges total about 382 MB, including TIFF headers and classification masks.

```sh
python3.12 -B verify_source.py
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PROJ_NETWORK=OFF
python -B -m unittest test_pipeline test_measure test_replay
```

To check anonymous access first, run `OPEN_COG_ACCESS=1 python -B reconstruct.py --first-training-site`. The full replay uses the original scene IDs, tiles and pixel positions. It checks the header, dimensions, registration, offsets, band order, entity tags, compressed bytes and decoded values. A replacement image will fail those checks. If a scene disappears, the table check still works.

```sh
set -e
OPEN_COG_ACCESS=1 python -B reconstruct.py
python -B audit.py
python -B seal.py training
python -B learn.py
python -B seal.py validation
python -B validate.py
python -B inference.py
python -B seal.py evaluation
python -B evaluate.py --evaluate-frozen-test
python -IB verify_measurements.py > readback.json
python -B display.py
```

The three `seal.py` calls record the analysis code and input register, all 27 neural checkpoints before validation, then the selected settings and scoring code before testing. Evaluation stops if the same directory already contains test results. These checks detect accidental changes. Anyone with file access can still inspect the underlying observations.

Inspect `holdout/decision.json` and `readback.json`. The independent scorer checks this specific cohort and validation winner. It uses explicit matrices for blurring and interpolation and a second formula for spectral angle. It also repeats the exploratory check with measured color. The `figures` folder contains indexed-color comparisons of every test field. On the reference environment, `python -B verify_source.py --compare` additionally checks exact equality of the validation table and five holdout artifacts. A mismatch warrants investigation before interpreting differences.

## Data and models

- [Evidence and limits](interpretation.md) covers the sampling failure, fixed comparators, training effort, spectral diagnostics and sensitivity checks.
- [Search records](selection) preserve the catalog addresses, ordered attempts and reasons for exclusion at 72 locations. [Source register](index.json) describes the 69 accepted locations. [Acquisition code](acquire.py) documents the original search. Rebuilds use [reconstruct.py](reconstruct.py) to retrieve the original scenes even if the catalog order changes.
- [Independent measurement record](reference/independent.json) includes the original comparison and the later color sensitivity check. [Timing observations](reference/timing.json) refer only to one host. [SHA256SUMS](SHA256SUMS) covers the shipped files. The three historical SHA-256 lists under `reference` describe the original experiment layout.
- The nine distributed checkpoints were trained for this study. No lab code or imagery, third-party weights or original satellite acquisitions are included.

## Sources and contributions

Mateo Bodon’s earlier work adapting a four-band model at Yale motivated the question. Codex designed and ran this separate study from public Sentinel-2 data. The results apply to the networks trained here.

Contains modified Copernicus Sentinel data 2020. Contains modified Copernicus Sentinel data 2021.

The [Sentinel-2 Level-2A GeoTIFFs](https://registry.opendata.aws/sentinel-2-l2a-cogs/) were located through [Earth Search](https://earth-search.aws.element84.com/v1). See the [Sentinel data licence](https://cds.climate.copernicus.eu/licences/ec-sentinel), [product notes](https://sentiwiki.copernicus.eu/web/s2-products) and [band and scene-classification descriptions](https://docs.sentinel-hub.com/api/latest/data/sentinel-2-l2a/). The blur-and-average experiment draws on [Lanaras and colleagues](https://arxiv.org/abs/1803.04271). The blur settings, input bands, network and sampling frame here are specific to this study. No endorsement is implied.
