"""No integer cuboid has all three face diagonals and its space diagonal integral."""

from hee.primitives.integers import IntTuple, is_square

PROPOSER = "@open-math"
OPENED_AT = "2026-11-15T00:00:00Z"
HISTORICAL = True


def domain(x: IntTuple) -> bool:
    if len(x.items) != 3:
        return False
    a, b, c = x.items
    return 1 <= a <= b <= c


def check(x: IntTuple) -> bool:
    a, b, c = x.items
    return not (
        is_square(a * a + b * b)
        and is_square(b * b + c * c)
        and is_square(a * a + c * c)
        and is_square(a * a + b * b + c * c)
    )
