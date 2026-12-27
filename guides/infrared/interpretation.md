# What the comparison can tell us

**Experiment and analysis by OpenAI Codex.** These measurements describe a public-data reconstruction exercise. They do not evaluate Mateo Bodon’s earlier lab model.

Start with the strongest comparison. When color is added, mean regional near-infrared error changes by +0.00006092 reflectance against the network selected on validation. The paired 95% interval runs from −0.00001171 to +0.00012415. Five regions improve, nineteen get worse. The interval admits a small benefit as well as a small penalty. Keep infrared alone for this exercise. Nothing here establishes that visible light is uninformative in general.

[Run the checks](README.md) · [Study plan](PROTOCOL.md) · [Every regional measurement](reference/regional-measures.csv) · [Independent readback](reference/independent.json)

## The sample that failed

The first design attempted one 512 × 512 window at each of 72 assigned North American locations in 2021. Every classification cell had to pass the mask. A single ineligible cell could rule out a complete window. By the 25th location, too few training sites remained to meet the required 28. The search finished for the coverage record, with ten training sites, three validation sites and ten test sites. No network was fit.

A check on training masks informed a second design with smaller windows. A later [accounting of the same 425 masks](reference/screen-2021/masks.csv) shows how the window rule affected coverage. At the original nine positions, 23 locations had a qualifying 512-pixel mask. Searching every 16 pixels yielded 28. Keeping that denser search and reducing the side to 160 pixels yielded 69. These counts say which sites had an admissible mask among the attempts already made. They are neither new acquisitions nor model scores.

Before searching a separate year, the [second protocol](PROTOCOL.md) fixed the smaller windows and retained the original geographic assignments. The same anchors were used twice, so the two years are not independent geographic replications.

## The sample that ran

Between June 1 and September 15, 2020, 69 locations passed. Three did not. D03 was assigned to training and E09 and F12 to validation. Each accepted location contributes up to four nonoverlapping windows of 160 × 160 pixels. The mask allows scene classes 4, 5 and 6, with classes 4 or 5 covering at least 80%. All four bands must have positive digital numbers.

| Use | Planned sites | Accepted sites | Fields |
|:--|--:|--:|--:|
| Training | 36 | 35 | 119 |
| Validation | 12 | 10 | 40 |
| Test | 24 | 24 | 87 |

The [site register](reference/regions.csv) records each split, location and acquisition. The [geographic check](reference/data-audit.json) compared 29,786 pairs of field centers in different regions, including 18,593 pairs across splits. The minimum distance was 247.264 km. It also checked 345 source blocks, band registration, mask placement and field hashes. The study does not independently rediscover every rejected scene.

The sample favors summer scenes with little cloud and mostly land. Regions span six latitude bands. The choice of locations, spatial dependence and the use of one scene per region limit transfer to other places, seasons and instruments.

## What each model saw

The source provides Level-2A blue, green, red and near-infrared reflectance on a common 10 m grid. Only products with zero offset, scale 0.0001 and processing baseline below 04.00 were eligible. A Gaussian blur with standard deviation 0.6 native pixels and radius three precedes aligned four-by-four averaging. Each input is 40 × 40. The model reconstructs only near-infrared, at 160 × 160. All color bands used in scoring are enlarged with the same bicubic rule.

Each convolutional network predicts a correction to the bicubic estimate. Four 3 × 3 convolutions end in 16 numbers per coarse cell. Pixel shuffle puts them in the corresponding four-by-four block. The 25-channel hidden layers in the infrared-only network give it 15,166 parameters. The four-input alternatives use width 24 and 14,776 parameters.

The masked model has exactly the four-band architecture but receives zero in each standardized visible channel. For each of three seeds, the masked and visible models had identical initialization and identical patch draws. The masked color weights stayed unchanged. The fourth input carried a gradient on 1,535 of the 1,536 updates. The all-zero final layer blocks the first backward signal to earlier layers. The [individual fit logs](reference/weights) preserve the checks.

There were nine CPU fits and 13,824 updates. Each update sampled six training regions with replacement and a field within each region. The training objective uses central patches. The three seed predictions were averaged before checkpoint selection. Validation chose update 1,536 for each network and penalty 0.0001 for both linear controls.

## Which alternative was strongest?

Each method faced the same simulated inputs and regional weighting. Iterative backprojection adds upsampled coarse residuals to the current image. It received the actual degradation operator, including in the sensitivity checks. The validation procedure compared infrared-only candidates before choosing a single rival. The four-input linear fit and the masked network were separate diagnostics.

| Method | Mean test RMSE |
|:--|--:|
| Nearest cell | 0.020794 |
| Bilinear | 0.019917 |
| Bicubic | 0.018774 |
| Backprojection, 1 step | 0.017916 |
| Backprojection, 2 steps | 0.017778 |
| Backprojection, 4 steps | 0.017739 |
| Backprojection, 8 steps | 0.017735 |
| Infrared linear fit | 0.017738 |
| Four-band linear fit | 0.017776 |
| Infrared-only network | 0.017249 |
| Color masked | 0.017287 |
| Four-band network | 0.017310 |

For the central 96 × 96 pixels in each field, pool the squared errors across the fields in a region. Take the square root, then average those regional scores equally. This uses 801,792 pixels in 24 regional units. Each of 20,000 bootstrap draws resampled 24 region IDs with replacement, using the same IDs for every endpoint. The interval takes linear 2.5th and 97.5th percentiles of the differences. It is conditional on the fitted networks and the observed set of regions.

The four-band model needed at least 1% lower mean error and an upper bound below −0.0001 against the selected control, plus a negative upper bound against the infrared-only network. Here those two comparators coincide. The masked comparison also had to favor four bands to isolate a color benefit. None of those conditions held. Mean error rose in all three paired single-seed comparisons.

| Four bands minus infrared alone | Mean change | 95% interval |
|:--|--:|:--|
| Nominal degradation | +0.000061 | −0.000012 to +0.000124 |
| Strong edges | +0.000080 | −0.000056 to +0.000212 |
| Error after reducing back to the input grid | +0.000096 | +0.000079 to +0.000115 |
| No additional blur | +0.000052 | −0.000016 to +0.000116 |
| Blur standard deviation 1.25 pixels | +0.000069 | −0.000009 to +0.000131 |
| Central 64 × 64 pixels | +0.000073 | −0.000019 to +0.000158 |

The strong-edge subset uses the top decile of reference gradient magnitude in each region. The 64-pixel check increases the border around the scored area. A separate choice omitting the longer backprojection methods again selected the infrared network. The median regional gap was +0.00008650. Leaving out any one latitude band kept the mean positive. The smallest gap was +0.00004137 and the largest +0.00008722 across those six omissions. The infrared-only network also reproduced its coarse input more closely in all 24 regions. Neither additional blur setting rescued the claim.

The [display generator](display.py) orders regions by the nominal paired difference. A03 is the lower middle example, E08 the greatest improvement and D07 the greatest loss. The first displayed field is the first retained in that region. Each crop shows a 960 m interior. The images map reflectance 0.05 through 0.58 to one common gray scale. The error map uses differences of absolute pixel errors, with color saturating at ±0.01. Display clipping has no role in scoring.

## When two errors cancel

Take a pixel with near-infrared 0.40 and red 0.10. The normalized difference vegetation index, (infrared − red) ÷ (infrared + red), equals 0.60. Predict both values 10% low and the index stays at 0.60. Now fix only infrared. The index becomes 0.31 ÷ 0.49, approximately 0.633. A better reconstruction of one band can make a ratio worse.

Spectral angle asks about direction in four-dimensional reflectance space. A common positive rescaling leaves direction unchanged. Both the ratio and the angle therefore convey different information from direct image error.

In fourteen regions the four-band method did better than the infrared-only network on both secondary scores while infrared RMSE rose. The first two rows use bicubic color as planned. The last two are a **post hoc diagnostic**. The scorer kept the nominal infrared estimates fixed and replaced only the reconstructed color bands with their measured values.

| Shared color used to score | Four-band change | 95% interval | Regions improved |
|:--|--:|:--|--:|
| Bicubic, NDVI absolute error | −0.00016346 | −0.00028213 to −0.00006580 | 18/24 |
| Bicubic, angle | −0.009340° | −0.015608° to −0.004239° | 20/24 |
| Measured, NDVI absolute error | +0.00002944 | −0.00004587 to +0.00008756 | 5/24 |
| Measured, angle | +0.001913° | −0.002698° to +0.005420° | 5/24 |

Both means changed sign. The later intervals cross zero. This establishes sensitivity to the companion colors used in scoring. It does not establish why the networks made their predictions. Even bicubic interpolation had slightly lower means on both original spectral measures than the four-band model, with 12 regional wins on each and intervals crossing zero.

Of 801,792 pixels, 142 were excluded from both spectral measures because measured red plus infrared was below 0.05. Restricting nominal infrared RMSE to that mask changes the paired gap to +0.00006093. The exact mask uses the sum of two observed digital numbers, with 500 included. Three pixels were exactly on that boundary. Comparing the independently converted reflectances with 0.05 gave the same mask for all 801,792 pixels here. Estimated NDVI denominators hit the 0.05 floor 17 times for four bands and 18 times for infrared alone. No invalid spectral norms occurred. The [per-region archive](reference/test-scores.json) includes counts and bias for every method.

| Reconstructed band | Mean regional bias | Mean RMSE | Pixels below 0 or above 1 |
|:--|--:|--:|--:|
| Blue, shared | +0.00000289 | 0.006252 | 0 |
| Green, shared | +0.00000349 | 0.007603 | 0 |
| Red, shared | +0.00000460 | 0.010317 | 0 |
| Infrared, bicubic | +0.00000826 | 0.018774 | 0 |
| Infrared, infrared alone | +0.00000463 | 0.017249 | 1 |
| Infrared, masked | +0.00000838 | 0.017287 | 0 |
| Infrared, four bands | +0.00000927 | 0.017310 | 0 |

## Reproduction and limits

On one Apple M3 Pro, the nine recorded neural fit times summed to 71.5 seconds. That excludes acquisition, linear fitting, validation and scoring. [Local timings](reference/timing.json) cover 40 single-thread calls per method, rotating their order over ten validation fields after warm-up. Each call reconstructs one 160 × 160 infrared image from a 40 × 40 input. The median CPU times were 159 µs for bicubic, 2,220 µs for infrared alone, 2,053.5 µs with color masked and 2,125.5 µs for four bands. The neural paths include all three seed predictions. File reads, simulated degradation and scoring were excluded. These figures describe this host and run only.

A [clean environment](reference/reproduction.json) reconstructed all inputs from the cached public byte ranges, then repeated training, validation and scoring without changes. All 27 checkpoints, the validation table, the saved nominal predictions and the decisions matched byte for byte. Timing receipts naturally vary. The separate [NumPy network](sample.py) reproduced all 96 region-by-method RMSEs within 6 × 10⁻¹¹ reflectance on that host. A fresh A03 request also worked without a prefilled cache.

The [measurement check](verify_measurements.py) independently recalculates the nominal regional results from the saved estimates and input pixels. A second Codex review supplied this implementation. It checks consistency and arithmetic. It cannot certify chronology or provide human peer review. The original protocols remain as written, including the description of the study as a private assessment when it began. No unsuccessful comparison was used to tune a new network on these test locations.

Contains modified Copernicus Sentinel data 2020. Contains modified Copernicus Sentinel data 2021.
