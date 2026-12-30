"""Plot test-region differences in near-infrared RMSE using only the standard library."""

import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLUE, RUST = "#163fc1", "#a03913"
ZERO, HALF_WIDTH, LIMIT = 220, 142, 600
TOP, PITCH = 142, 26


def signed(value):
    return f"{value:+.0f}".replace("-", "−") if value else "0"


def differences():
    """Keep the study's region order and scale the unrounded paired differences."""
    ledger = json.loads((HERE / "reference/decision.json").read_bytes())
    scores = ledger["primary"]
    order = ledger["order"]
    values = scores["by_region"]
    if (
        scores["method"] != "multi"
        or scores["control"] != "nir"
        or scores["endpoint"] != "rmse"
        or len(order) != 24
        or len(values) != 24
        or any(not re.fullmatch(r"[A-F][0-9]{2}", key) for key in values)
        or order != sorted(values, key=values.get)
    ):
        raise ValueError("Expected the published four-band comparison in ascending order")
    rows = [(name, values[name] * 1_000_000) for name in order]
    if (
        sum(delta < 0 for _, delta in rows) != scores["wins"]
        or scores["wins"] != 5
        or not all(0.5 < abs(delta) < LIMIT for _, delta in rows)
    ):
        raise ValueError("Check the published sample, axis range and label precision")
    return rows


def render(path):
    rows = differences()
    labels = ", ".join(f"{name} {signed(value)}" for name, value in rows)
    parts = [
        f"""<svg xmlns="http://www.w3.org/2000/svg" width="380" height="705" viewBox="0 0 456 846"
     role="img" aria-labelledby="title" aria-describedby="desc">
<title id="title">Change in near-infrared error by test region</title>
<desc id="desc">Four-band RMSE minus infrared-only RMSE, in millionths of surface reflectance.
Four bands had lower error in five regions and higher error in nineteen.
The 95 percent interval for the mean difference includes zero.
{labels}. Contains modified Copernicus Sentinel data 2020.</desc>
<metadata>Study and chart by Codex.</metadata>
<path fill="#f4f7fa" d="M0 0h456v846H0z"/>
<g font-family="Arial, sans-serif" fill="#132539">
<text x="17" y="36" font-size="29" font-weight="bold">Near-infrared RMSE</text>
<text x="17" y="67" font-size="23">Four bands minus infrared alone</text>
<text x="17" y="94" font-size="23">Millionths of surface reflectance</text>"""
    ]

    bottom = TOP + len(rows) * PITCH
    for i in range(1, len(rows), 2):
        parts.append(f'<path d="M9 {TOP + PITCH * i}h438v{PITCH}H9z" fill="#e8eff6"/>')
    for tick in (-LIMIT, -LIMIT // 2, 0, LIMIT // 2, LIMIT):
        x = ZERO + tick * HALF_WIDTH / LIMIT
        color = "#778b9f" if tick == 0 else "#ccd7e1"
        parts.append(f'<path d="M{x:g} {TOP}V{bottom}" stroke="{color}"/>')
        if tick in (-LIMIT, 0, LIMIT):
            parts.append(
                f'<text x="{x:g}" y="130" font-size="21" fill="#445d70" text-anchor="middle">'
                f'{signed(tick)}</text>'
            )
    for i, (name, delta) in enumerate(rows):
        y = TOP + PITCH * i + PITCH // 2
        width = HALF_WIDTH * abs(delta) / LIMIT
        x = ZERO - width if delta < 0 else ZERO
        color = BLUE if delta < 0 else RUST
        parts.append(
            f'<g font-size="22"><text x="17" y="{y + 8}">{name}</text>'
            f'<rect x="{x:.5f}" y="{y - 7}" width="{width:.5f}" height="14" fill="{color}"/>'
            f'<text x="438" y="{y + 8}" text-anchor="end" fill="{color}" font-weight="bold">'
            f'{signed(delta)}</text></g>'
        )
    split = TOP + PITCH * sum(value < 0 for _, value in rows)
    parts.append(
        f"""<path d="M9 {split}H447" stroke="#a2b4c5"/>
<text x="17" y="797" font-size="20" fill="#445d70">Contains modified Copernicus <tspan
 x="17" dy="24">Sentinel data 2020.</tspan></text>
</g></svg>"""
    )
    path.write_text("\n".join(parts) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("regions.svg"))
    render(p.parse_args().out)
