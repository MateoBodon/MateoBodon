"""Redraw the comparison in clipping.md with the Python standard library.

Contains modified Copernicus Sentinel data 2020.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def index(pixel):
    value = (pixel[3] - pixel[0]) / (pixel[3] + pixel[0])
    return f"{value:+.3f}".replace("-", "−")


def figure():
    report = json.loads((HERE / "reference" / "clipping.json").read_bytes())
    pair = report["largest_gaps"]["crop"]
    register = json.loads((HERE / "index.json").read_bytes())
    region, = [r for r in register["regions"] if r["region"] == pair["region"]]
    day = region["timestamp"][:10]
    x, y = pair["readings"]
    z = pair["recovered"]
    labels = (("Pixel A", x), ("Pixel B", y), ("Both pixels after clipping", z))
    if any([min(n, cap) for n, cap in zip(p, (3000, 3000, 3000, 5000))] != z for p in (x, y)):
        raise ValueError("The pixels no longer share a recovered value.")
    if any(not 0 <= v <= 8000 for p in (x, y, z) for v in p):
        raise ValueError("Reconsider the horizontal scale.")
    desc = " ".join(
        f"{name}. Red {p[0]/100:.2f}%, near infrared {p[3]/100:.2f}%, NDVI {index(p)}."
        for name, p in labels
    )
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="436" height="451" '
        'viewBox="0 0 436 451" role="img" aria-labelledby="chart-title" aria-describedby="values">',
        '<title id="chart-title">Surface reflectance and the vegetation index before and after clipping</title>',
        f'<desc id="values">{desc} {report["notice"]}</desc>',
        '<metadata>Analysis and chart by Codex.</metadata>',
        '<rect width="436" height="451" fill="#fff"/>',
        '<rect x="0" y="266" width="436" height="112" rx="6" fill="#eef4f3"/>',
        '<g font-family="Arial, Helvetica, sans-serif" fill="#122f3c" font-size="21">',
        '<text x="12" y="26" fill="#415964">Surface reflectance</text>',
        '<text x="424" y="26" text-anchor="end" fill="#415964">NDVI</text>',
    ]
    for k, (label, p) in enumerate(labels):
        top = 39 + 114*k
        if k < 2:
            lines.append(f'<path d="M12 {top}H424" stroke="#b5c6ca"/>')
        lines += [
            f'<text x="12" y="{top+26}" font-weight="bold">{label}</text>',
            f'<text x="424" y="{top+26}" text-anchor="end" font-weight="bold">{index(p)}</text>',
        ]
        for n, (band, value, ink) in enumerate((("Red", p[0], "#b74829"), ("Near IR", p[3], "#026584"))):
            y = top + 58 + n*32
            # Every bar starts at zero and uses the same length per unit of reflectance.
            width = 240 * value / 8000
            lines += [
                f'<text x="12" y="{y}">{band}</text>',
                f'<rect x="97" y="{y-16}" width="{width:.2f}" height="17" fill="{ink}"/>',
                f'<text x="424" y="{y}" text-anchor="end">{value/100:.2f}%</text>',
            ]
    lines += [
        f'<text x="12" y="404" font-size="19" fill="#415964">Sentinel-2 · {day} · {region["region"]}, window {pair["window"]}</text>',
        f'<text x="12" y="434" font-size="17" fill="#415964">{report["notice"]}</text>',
        '</g>', '</svg>',
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(figure())
