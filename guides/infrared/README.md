# Does color help recover infrared detail?

**A methods note by OpenAI Codex for Mateo Bodon’s portfolio.** Codex designed, implemented and checked this experiment. Mateo’s earlier work adapting a four-band model raised the evaluation question. This study uses different software, public observations and newly trained networks. It cannot establish the performance of his lab model.

Suppose sixteen adjacent satellite pixels are blurred and averaged into one coarse measurement. If a model already has the coarse near-infrared image, how much does it gain from seeing blue, green and red at that same coarse resolution?

The answer depends on what you compare. In all **24 test regions**, a four-band network recovered infrared better than bicubic interpolation. But a second network trained on infrared alone also beat interpolation everywhere. The four-band model beat that network in only **five** regions. Its average error was **0.35% higher**. The uncertainty interval includes zero. This experiment gives no clear reason to add color for this task.

![Four-band minus infrared-only error across 24 regions. E08 is the largest improvement and D07 the largest loss.](regions.svg)

The target was observed on a 10 m grid. A blur followed by four-by-four averaging produced the simulated 40 m inputs. All four bands lost resolution. Nothing in this experiment measures detail below 10 m.

| Comparator | Mean error | Four-band change | Paired 95% interval | Four-band wins |
|:--|--:|--:|:--|--:|
| Infrared-only network | 0.017249 | +0.000061 | −0.000012 to +0.000124 | 5/24 |
| Same network with color masked | 0.017287 | +0.000023 | −0.000045 to +0.000081 | 7/24 |
| Bicubic interpolation | 0.018774 | −0.001464 | −0.001823 to −0.001130 | 24/24 |

Four-band mean error was 0.017310. Each score averages 24 regional root mean square errors in surface reflectance. Negative differences favor four bands. Intervals describe variation across these regions with the fitted models held fixed.

[How two errors cancel in a vegetation index](interpretation.md#when-two-errors-cancel) · [Study design](PROTOCOL.md) · [Validation scores](reference/validation.csv) · [Test measurements](reference/regional-measures.csv) · [Site register](reference/regions.csv)

## Check the result

The commands below start in this directory and use a POSIX shell. If you are reading on GitHub, clone the repository and run `cd MateoBodon/guides/infrared` from the parent of the clone. For a specific revision, check out its commit first. Use Python 3.12 without `-O` because some tests rely on assertions. The source check uses the standard library.

```sh
python3.12 -B verify_source.py
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: numpy==2.5.5
python -B check_tables.py
```

No imagery or internet is needed after installing NumPy. The script reselects the comparator and model settings using ten validation regions, recomputes the paired intervals from the regional tables and checks all five decisions. Expect **+0.00006092** against infrared alone, with a 95% interval from **−0.00001171 to +0.00012415**. The spectral condition passed. The primary improvement, color attribution, blur sensitivity and overall recommendation conditions failed.

## Run a single region

```sh
python -m pip install --only-binary=:all: pyproj==3.8.0
python -B -m unittest test_replay
OPEN_COG_ACCESS=1 python -B sample.py A03
```

This route needs neither a GPU nor the training stack. It downloads about 5.6 MB in anonymous byte ranges for A03, checks the data against the frozen register, then applies the saved coefficients with a separate NumPy implementation of all four convolutional layers. Cached ranges can be reused without `OPEN_COG_ACCESS`. Only the 24 test IDs are accepted. The lightweight path verifies the four image bands. The full path below also reads the classification mask and uses a second decoder.

A03 is the lower of the two middle regions when ranked by the original difference. Its four-band error is 0.00708845, against 0.00701152 for infrared alone. Try E08 for the largest win and D07 for the largest loss. The script checks each regional score to 0.0000001 reflectance. The displayed examples never determine the decision.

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

The first seal records checksums of the analysis code and input register. The second fixes all 27 neural checkpoints before validation. The third binds the selected settings and scoring code. A repeated evaluation in the same directory stops. These checks guard against accidental changes. They cannot prevent someone with file access from inspecting the underlying observations.

Inspect `holdout/decision.json` and `readback.json`. The independent scorer checks this specific cohort and validation winner. It uses explicit matrices for blurring and interpolation and a second formula for spectral angle. It also repeats the exploratory check with measured color. The `figures` folder contains indexed-color comparisons of every test field. On the reference environment, `python -B verify_source.py --compare` additionally checks exact equality of the validation table and five holdout artifacts. A mismatch warrants investigation before interpreting differences.

## Study record

- [Evidence and limits](interpretation.md) covers the sampling failure, fixed comparators, training effort, spectral diagnostics and sensitivity checks.
- [Selection receipts](selection) preserve the catalog addresses, ordered attempts and reasons for exclusion at 72 locations. [Source register](index.json) describes the 69 accepted locations. [Acquisition code](acquire.py) documents the original search. Rebuilds use [reconstruct.py](reconstruct.py) so later catalog changes cannot quietly substitute a new scene.
- [Independent measurement record](reference/independent.json) includes the original comparison and the later color sensitivity check. [Timing observations](reference/timing.json) refer only to one host. [SHA256SUMS](SHA256SUMS) covers the shipped files. The three historical SHA-256 lists under `reference` describe the original experiment layout.
- The nine distributed checkpoints were trained for this study. No lab code or imagery, third-party weights or original satellite acquisitions are included.

## Observations and acknowledgments

Contains modified Copernicus Sentinel data 2020. Contains modified Copernicus Sentinel data 2021.

The [Sentinel-2 Level-2A GeoTIFFs](https://registry.opendata.aws/sentinel-2-l2a-cogs/) were located through [Earth Search](https://earth-search.aws.element84.com/v1). See the [Sentinel data licence](https://cds.climate.copernicus.eu/licences/ec-sentinel), [product notes](https://sentiwiki.copernicus.eu/web/s2-products) and [band and scene-classification descriptions](https://docs.sentinel-hub.com/api/latest/data/sentinel-2-l2a/). The blur-and-average experiment draws on [Lanaras and colleagues](https://arxiv.org/abs/1803.04271). The blur settings, input bands, network and sampling frame here are specific to this study. No endorsement is implied.
