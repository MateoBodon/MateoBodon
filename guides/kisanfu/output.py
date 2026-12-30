"""Kisanfu, 2024. Run with Python 3.10+ and no third-party packages.

KFM, Résultats du quatrième trimestre 2024, page 1, opening paragraph:
https://en.cmoc.com/uploadfile/2025/0416/20250416051529498.pdf
Values are reported tonnes, approximately. Cobalt means metal contained
in cobalt hydroxide. Copper means copper cathodes. No ore mass is used.
"""
from argparse import ArgumentParser
from datetime import date
from fractions import Fraction
from typing import NamedTuple


class Output(NamedTuple):
    days: int
    copper: int
    cobalt: int

    def metrics(self):
        return (
            Fraction(self.copper, self.days),
            Fraction(self.cobalt, self.days),
            Fraction(1000 * self.cobalt, self.copper),
        )


start, split, end = date(2024, 1, 1), date(2024, 10, 1), date(2025, 1, 1)
year = Output((end - start).days, 200_013, 85_917)
quarter = Output((end - split).days, 53_055, 22_062)
earlier = Output(*(a - b for a, b in zip(year, quarter)))

labels = ("Copper cathodes per day", "Contained cobalt per day", "Cobalt per tonne of copper")
units = ("t", "t", "kg")


def changes(base):
    return tuple(q / b - 1 for b, q in zip(base.metrics(), quarter.metrics()))


def cross_check():
    # Check the result using shares of the year, without daily averages.
    days, copper, cobalt = (Fraction(q, a) for q, a in zip(quarter, year))

    def relative_rate(a, b):
        return a * (1 - b) / (b * (1 - a))

    growth = changes(earlier)
    if tuple(1 + x for x in growth) != (
        relative_rate(copper, days),
        relative_rate(cobalt, days),
        relative_rate(cobalt, copper),
    ):
        raise ArithmeticError("Annual shares disagree with the direct calculation")
    if any(a + b != y for a, b, y in zip(earlier, quarter, year)):
        raise ArithmeticError("The two periods do not add up to the year")
    return days, copper, cobalt


def percentage(x):
    return f"{float(x):+.1%}"


def report():
    shares = cross_check()
    for label, data in (("Jan–Sep", earlier), ("Oct–Dec", quarter), ("2024", year)):
        print(f"{label:7}  {data.days} days   Cu {data.copper:,} t   Co {data.cobalt:,} t")
    print()
    for name, a, q, unit, growth in zip(
        labels, earlier.metrics(), quarter.metrics(), units, changes(earlier)
    ):
        print(f"{name:28} {float(a):7.2f} to {float(q):7.2f} {unit}  {percentage(growth)}")
    print()
    print("Oct–Dec shares of 2024")
    for name, share in zip(("Days", "Copper", "Cobalt"), shares):
        print(f"{name:7}  {float(share):.2%}")
    print()
    print("With the full year as the reference, including Oct–Dec")
    for name, growth in zip(labels, changes(year)):
        print(f"{name:28} {percentage(growth)}")


def chart():
    cross_check()
    # The three bars share a linear axis. Opposite signs meet at x=181.
    zero, step = 181, 27.6
    navy, positive, negative = "#132c42", "#135f8c", "#ae481e"
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="508" height="397" viewBox="0 0 508 397" role="img" aria-labelledby="title desc">',
        '<title id="title">Kisanfu output in the last quarter of 2024</title>',
        '<desc id="desc">Change from the first nine months of the year. Both daily averages rose. The ratio of cobalt to copper fell.</desc>',
        '<rect width="508" height="397" fill="#f8faf9"/>',
        f'<g font-family="Arial, Helvetica, sans-serif" font-size="23" fill="{navy}">',
        '<text x="23" y="35" font-size="24" font-weight="bold">Kisanfu, October–December 2024</text>',
        '<text x="23" y="64" fill="#385268">Change from January–September</text>',
    ]
    for tick in (-5, 0, 5, 10):
        x = zero + step * tick
        label = str(tick).replace("-", "−") + "%"
        lines.append(f'<text x="{x}" y="370" text-anchor="middle" font-size="22" fill="#385268">{label}</text>')
    for i, (name, change) in enumerate(zip(labels, changes(earlier))):
        top = 123 + 93 * i
        end_x = zero + float(change) * 100 * step
        value = percentage(change).replace("-", "−")
        color = negative if change < 0 else positive
        if not zero-5*step <= end_x <= zero+10*step:
            raise ValueError("A bar lies beyond the scale of this figure")
        lines.extend([
            f'<text x="23" y="{top-13}">{name}</text>',
            f'<text x="482" y="{top-13}" fill="{color}" font-weight="bold" text-anchor="end">{value}</text>',
            f'<path d="M{zero-5*step} {top+10}H{zero+10*step}" stroke="#cbd6db" stroke-width="1.5"/>',
        ])
        for tick in (-5, 0, 5, 10):
            x = zero + step * tick
            shade = navy if tick == 0 else "#c0cdd3"
            lines.append(f'<path d="M{x} {top-3}v26" stroke="{shade}" stroke-width="1.5"/>')
        lines.append(
            f'<rect x="{min(end_x, zero):.3f}" y="{top}" width="{abs(end_x-zero):.3f}" height="20" fill="{color}"/>'
        )
    lines.append("</g></svg>")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = ArgumentParser(description="Compare average output over two parts of 2024.")
    parser.add_argument("-s", "--svg", action="store_true", help="Print the SVG figure instead of the numerical results.")
    if parser.parse_args().svg:
        print(chart())
    else:
        report()
