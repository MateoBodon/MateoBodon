"""Draw the three par yields at the two September month ends on one scale.

Run python3 compare.py > september.svg in this directory. The lines join
two observations. They do not interpolate daily rates.
"""

from datetime import date

from curve import SNAPSHOT, TERMS, read_csv, validate


def draw():
    days = (date(2022, 9, 30), date(2024, 9, 30))
    quotes = validate(read_csv(SNAPSHOT))
    series = {d: dict(zip(TERMS, quotes[d])) for d in days}
    colors = {"2Y": "#1848bd", "10Y": "#17293e", "3M": "#aa390f"}
    print(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 464 330" '
        'width="464" height="330" role="img" aria-labelledby="title detail">'
    )
    print('<title id="title">U.S. Treasury par yields on September 30, 2022 and 2024</title>')
    print(
        '<desc id="detail">The ten-year starts between the two-year and the '
        "three-month yield. The two shorter yields trade places.</desc>"
    )
    print('<rect width="464" height="330" rx="8" fill="#f6f8fa"/>')
    print(
        '<g fill="#17293e" font-size="23" font-family="Arial, Helvetica, sans-serif">'
    )
    for d, x, anchor in zip(days, (19, 445), ("start", "end")):
        print(
            f'<text x="{x}" y="36" text-anchor="{anchor}" font-weight="bold">'
            f"Sep {d.day}, {d.year}</text>"
        )
    print('<path d="M19 54H445 M19 281H445" stroke="#bcc8d4" fill="none"/>')
    for term, stroke in colors.items():
        start, end = [series[d][term] for d in days]
        left, right = (78 + (473 - y) * 1.35 for y in (start, end))
        for ink, width in (("#f6f8fa", 9), (stroke, 4)):
            print(
                f'<path d="M151 {left:.2f}L313 {right:.2f}" '
                f'stroke="{ink}" stroke-width="{width}"/>'
            )
        print(f'<g fill="{stroke}" font-weight="bold">')
        for x, y in ((151, left), (313, right)):
            print(f'<circle cx="{x}" cy="{y:.2f}" r="6"/>')
        print(
            f'<text x="137" y="{left+8:.2f}" text-anchor="end">{term}  {start/100:.2f}%</text>'
        )
        print(f'<text x="327" y="{right+8:.2f}">{end/100:.2f}%  {term}</text>')
        print("</g>")
    print(
        '<text x="232" y="314" text-anchor="middle" fill="#384d62">'
        "U.S. Treasury par yields</text></g></svg>"
    )


if __name__ == "__main__":
    draw()
