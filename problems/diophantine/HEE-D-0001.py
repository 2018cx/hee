"""Four positive fifth powers never sum to a fifth power.

Euler's sum-of-powers conjecture (1769), case k = 5. Refuted by L. J. Lander and T. R. Parkin (1966)
with a computer search: 27^5 + 84^5 + 110^5 + 133^5 = 144^5.
"""

from hee.primitives.integers import IntTuple

PROPOSER = "Leonhard Euler (1769)"
HISTORICAL = True


def domain(x: IntTuple) -> bool:
    if len(x.items) != 5:
        return False
    a, b, c, d, e = x.items
    return 1 <= a <= b <= c <= d < e


def check(x: IntTuple) -> bool:
    a, b, c, d, e = x.items
    return a**5 + b**5 + c**5 + d**5 != e**5
