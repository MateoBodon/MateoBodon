"""Print the analytical fourth-strike bound as a standalone SVG."""

from fractions import Fraction

from check import NOW, limit

LEFT, RIGHT, BOTTOM = 65, 635, 350


def x(strike):
    return LEFT + (RIGHT - LEFT) * (float(strike) - 125) / 25


def y(cents):
    return BOTTOM - 3.1 * float(cents)


def point(strike):
    return f"{x(strike):.4f},{y(limit(strike) * 100):.4f}"


def chart():
    # Exact kink for the line. Annotate the strongest strike on the cent grid.
    best = Fraction(14545, 100)
    top = float(100 * limit(best))
    corner = point(NOW)
    cx, cy = point(best).split(",")
    left = []
    for cents in (0, 20, 40, 60, 80):
        row = y(cents)
        left.append(f'<path stroke="#c6d0df" d="M{LEFT} {row}H{RIGHT}"/>')
        left.append(f'<text x="48" y="{row + 8}">{cents}</text>')
    ticks = []
    for k in range(125, 151, 5):
        ticks.append(f'<text x="{x(k):.1f}" y="385">{k}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="680" height="448" viewBox="0 0 680 448" role="img" aria-labelledby="title desc">
  <title id="title">A lower bound on the pricing error for a fourth put strike</title>
  <desc id="desc">Start with puts at 100, 125 and 150. The lower limit on the worst expiry-only pricing error rises from zero at 125 to just over 81.8 cents at the exercise boundary, then drops to zero at 150. Every fit exceeds the plotted limit.</desc>
  <rect width="680" height="448" fill="#fff"/>
  <g fill="#233954" font-family="system-ui, sans-serif" font-size="25">
    <text x="26" y="40" font-weight="600">Lower bound on the worst error (¢)</text>
    <path fill="#e8f0ff" d="M{LEFT} {BOTTOM}L{corner}L{RIGHT} {BOTTOM}Z"/>
    <g text-anchor="end">{"".join(left)}</g>
    <path stroke="#657d9d" d="M{LEFT} 77V{BOTTOM}H{RIGHT}" fill="none"/>
    <path d="M{cx} {cy}V{BOTTOM}" stroke-dasharray="6 6" stroke="#516789" stroke-width="2"/>
    <path d="M{LEFT} {BOTTOM}L{corner}L{RIGHT} {BOTTOM}" stroke-width="6" stroke-linejoin="round" fill="none" stroke="#1949ba"/>
    <circle cx="{cx}" cy="{cy}" r="9" fill="#a0360c" stroke="white" stroke-width="3"/>
    <text x="215" y="86" font-weight="650" fill="#92330c">{top:.1f}¢ at {float(best):.2f}</text>
    <path d="M427 78H478L518 94" fill="none" stroke="#92330c" stroke-width="2"/>
    <g text-anchor="middle">{"".join(ticks)}
      <text x="350" y="430">Fourth strike ($)</text>
    </g>
  </g>
</svg>'''


if __name__ == "__main__":
    print(chart())
