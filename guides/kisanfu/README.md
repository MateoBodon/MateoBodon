# Copper and cobalt output at Kisanfu

Kisanfu produced an average of 240 tonnes of cobalt a day in the last quarter of 2024, up from 233 in the first nine months. Copper output grew faster. The mine produced about **416 kg of cobalt per tonne of copper cathodes**, down from 435 kg.

![At Kisanfu, daily copper output rose 7.5% and daily cobalt output rose 2.9% from January–September to October–December 2024. Cobalt per tonne of copper fell 4.3%.](output.svg)

## From satellite images to production figures

A Yale team studied three copper and cobalt mines in the Democratic Republic of the Congo for [Tearline](https://www.nga.mil/assets/files/2025_Tearline_Yearbook_web.pdf#page=39). In [Figure 17 on page 45](https://www.nga.mil/assets/files/2025_Tearline_Yearbook_web.pdf#page=45), satellite images from 2023 and 2025 show six new circular thickeners at Kisanfu. These tanks separate solids from liquid. The images show where the plant expanded. They cannot tell us how much metal it produced or when each tank entered service.

For production, the source is [Kisanfu Mining’s fourth-quarter bulletin](https://en.cmoc.com/uploadfile/2025/0416/20250416051529498.pdf). The first paragraph gives approximate tonnages for the quarter and the whole year. Copper refers to copper cathodes. The cobalt figure counts only the metal contained in cobalt hydroxide.

## Choosing the comparison period

Subtracting the fourth quarter from the annual total gives production for January through September. Those nine months covered 274 days, including February 29. The final quarter covered 92.

| 2024 | Copper | Cobalt |
| :--- | ---: | ---: |
| Full year | 200,013 | 85,917 |
| Oct–Dec | 53,055 | 22,062 |
| Jan–Sep | 146,958 | 63,855 |

The mine produced about 536 tonnes of copper cathodes a day in the first period and 577 in the second, a **7.5%** increase. Comparing the last quarter with the whole year gives **5.5%** because the higher quarter also lifts the annual average.

The fourth quarter contained **25.14% of the year’s days**. At an unchanged daily rate, it would have accounted for the same share of each metal. Kisanfu produced **25.68% of its cobalt** and **26.53% of its copper** in that period. The larger share for copper explains why the cobalt-to-copper ratio fell.

## Reproduce the calculation

Run the [script](output.py) in this directory with Python 3.10 or later. It uses the standard library and the four quantities in the bulletin. It checks the daily averages and the output ratio against the shares of the annual totals.

```sh
python3 output.py
python3 output.py -s
```

The second command prints the SVG. Percentages use unrounded ratios. These calendar-day averages cannot separate the effects of ore grade, recovery and operating time.

## Study credits

Prince Osaji led the study with Luca Girodon, Keith Pemberton, Mateo Bodon and Ty Kushi. Tearline published it on December 5, 2025 (DOI 10.63836/pxvc-010m). Codex prepared this separate analysis of Kisanfu Mining’s production figures, the chart and the code.
