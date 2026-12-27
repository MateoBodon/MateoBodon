"""Render the paired test-region differences as a dependency-free SVG."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render(path):
    ledger = json.loads((HERE / "reference/decision.json").read_text())
    scores = ledger["primary"]
    if scores["control"] != "nir" or scores["wins"] != 5:
        raise ValueError("this graphic accompanies the published infrared comparison")
    ids = ledger["order"]
    values = [scores["by_region"][s] * 10000 for s in ids]
    if len(ids) != 24 or not all(-6 < x < 6 for x in values) or values != sorted(values):
        raise ValueError("wrong sample")
    left, right = "#163fc1", "#a03913"
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="466" viewBox="0 0 600 466" role="img" aria-labelledby="title desc">
<title id="title">What changed when the network saw color?</title>
<desc id="desc">In five test regions the four-band model reduced near-infrared error. In nineteen it increased error. The 95 percent interval for the average includes zero. One unit is 0.0001 reflectance. Contains modified Copernicus Sentinel data 2020.</desc>
<path fill="#eff4fa" d="M0 0h600v466H0z"/>
<g font-family="Arial, sans-serif" fill="#132539">
<text x="26" y="44" font-size="27" font-weight="bold">What changed when the model saw color?</text>
<text x="26" y="79" font-size="21">Four-band error minus infrared-only error</text>
<text x="26" y="107" font-size="19">One bar per region · Units of 0.0001 reflectance</text>''']
    for tick in [6, 3, 0, -3, -6]:
        y = 245 - tick * 18
        color = "#65758d" if tick == 0 else "#c1cede"
        label = ("+" if tick > 0 else "−" if tick < 0 else "") + str(abs(tick))
        parts.append(f'<path d="M56 {y}H573" stroke="{color}" stroke-width="1.25"/>')
        parts.append(f'<text x="45" y="{y+6}" text-anchor="end" font-size="18">{label}</text>')
    for i, d in enumerate(values):
        y = min(245 - 18 * d, 245)
        x = 58 + 21.5 * i
        tone = left if d < 0 else right
        parts.append(f'<rect x="{x}" y="{y:.5f}" width="17" height="{18*abs(d):.5f}" fill="{tone}">'
                     f'<title>{ids[i]} {d:+.3f}</title></rect>')
    parts.extend(['''<g font-size="19" font-weight="600">
<text x="85" y="338" fill="#163fc1">E08</text>
<path d="M303 249v11" stroke="#132539" stroke-width="1.5"/><text x="303" y="280" text-anchor="middle">A03</text>
<text x="503" y="178" fill="#a03913">D07</text>
</g>
<text x="26" y="394" font-size="21" fill="#163fc1" font-weight="bold">5 regions improved</text>
<text x="574" y="394" text-anchor="end" font-size="21" fill="#a03913" font-weight="bold">19 got worse</text>
<text x="26" y="428" font-size="16">Contains modified Copernicus Sentinel data 2020.</text>
<text x="26" y="449" font-size="16">Experiment and figure by OpenAI Codex.</text>
</g></svg>'''])
    path.write_text("\n".join(parts) + "\n", encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("regions.svg"))
    render(p.parse_args().out)

