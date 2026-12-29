"""Print the analytical fourth-strike bound as a standalone SVG."""

from fractions import Fraction

from check import NOW, limit

LEFT, RIGHT, BOTTOM = 53, 515, 345


def x(strike):
    return LEFT + (RIGHT - LEFT) * (float(strike) - 125) / 25


def y(cents):
    return BOTTOM - 2.7 * float(cents)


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
        left.append(f'<text x="42" y="{row + 8}">{cents}</text>')
    ticks = []
    for k in range(125, 151, 5):
        ticks.append(f'<text x="{x(k):.1f}" y="381">{k}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="548" height="438" viewBox="0 0 548 438" role="img" aria-labelledby="title desc">
  <title id="title">Pricing error with a forward of $156.25 and a discount factor of 0.64</title>
  <desc id="desc">For European fits with the same forward price and discount factor, start with strikes of 100, 125 and 150. The lower bound on the largest error peaks at the exercise boundary. For a fourth strike of 145.45, the error must exceed 81.8 cents.</desc>
  <rect width="548" height="438" fill="#fff"/>
  <g fill="#233954" font-family="system-ui, sans-serif" font-size="25">
    <text x="18" y="34" font-weight="620">Lower bound on the largest error (¢)</text>
    <text x="18" y="69" fill="#405572" font-size="24">Forward $156.25, discount factor 0.64</text>
    <path fill="#e8f0ff" d="M{LEFT} {BOTTOM}L{corner}L{RIGHT} {BOTTOM}Z"/>
    <g text-anchor="end">{"".join(left)}</g>
    <path stroke="#657d9d" d="M{LEFT} 110V{BOTTOM}H{RIGHT}" fill="none"/>
    <path d="M{cx} {cy}V{BOTTOM}" stroke-dasharray="6 6" stroke="#516789" stroke-width="2"/>
    <path d="M{LEFT} {BOTTOM}L{corner}L{RIGHT} {BOTTOM}" stroke-width="6" stroke-linejoin="round" fill="none" stroke="#1949ba"/>
    <circle cx="{cx}" cy="{cy}" r="9" fill="#a0360c" stroke="white" stroke-width="3"/>
    <text x="124" y="119" font-weight="650" fill="#92330c">{top:.1f}¢ at ${float(best):.2f}</text>
    <path d="M345 111H384L420 122" fill="none" stroke="#92330c" stroke-width="2"/>
    <g text-anchor="middle">{"".join(ticks)}
      <text x="284" y="423">Fourth strike ($)</text>
    </g>
  </g>
</svg>'''


if __name__ == "__main__":
    print(chart())
