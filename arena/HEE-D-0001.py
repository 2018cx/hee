"""Four positive fifth powers never sum to a fifth power."""

from hee.primitives.integers import IntTuple

PROPOSER = "@leonhard-euler"
OPENED_AT = "2026-11-01T00:00:00Z"
HISTORICAL = True


def domain(x: IntTuple) -> bool:
    if len(x.items) != 5:
        return False
    a, b, c, d, e = x.items
    return 1 <= a <= b <= c <= d < e


def check(x: IntTuple) -> bool:
    a, b, c, d, e = x.items
    return a**5 + b**5 + c**5 + d**5 != e**5
